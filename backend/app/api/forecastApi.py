"""
Forecast API

Handles forecast retrieval with intelligent caching:
1. Resolve beach name (via beachApi)
2. Check forecast cache (DATE-BASED)
3. If cache miss → Refresh from Stormglass
4. Store forecasts with beach_name and is_saved=FALSE

Integrates with beachApi for beach resolution.
"""

from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import logging
import httpx

from fastapi import APIRouter, HTTPException, Depends

from app.services.forecastService import ForecastService
from app.services.supabase_client import SupabaseClient
from app.schemas.forecastSchema import ForecastRequest, ForecastResponse, ForecastPoint
from app.config import get_settings

router = APIRouter(prefix="/api/forecast", tags=["forecast"])
logger = logging.getLogger(__name__)


def get_supabase_client() -> SupabaseClient:
    """Dependency to get Supabase client"""
    settings = get_settings()
    return SupabaseClient(
        url=settings.supabase_url,
        key=settings.supabase_key
    )


async def call_beach_api(beach_names: list[str]) -> Dict[str, Any]:
    """
    Call beachApi to resolve beach name to coordinates.
    
    This is an internal helper that makes an HTTP call to the beach resolution endpoint.
    """
    import httpx
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/beach/resolve",
            json={"beach_names": beach_names},
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()


@router.post("/point", response_model=ForecastResponse)
async def forecast_point(
    req: ForecastRequest,
    supabase: SupabaseClient = Depends(get_supabase_client)
):
    """
    Fetch forecast with intelligent caching.
    
    Workflow:
    1️⃣ Resolve Beach (via beachApi)
       - Tries all name variations
       - Returns: {beach_name, lat, lon, country, region, facing_azimuth, source}
    
    2️⃣ Check Cache (DATE-BASED)
       - Query: forecasts created TODAY for this beach
       - If FOUND → Return cached ⚡ ZERO Stormglass calls
    
    3️⃣ Cache Miss: Refresh Forecasts
       - DELETE old unsaved forecasts for this beach
       - Call Stormglass (7 days = ~168 records)
       - Store with is_saved=FALSE
       - Return fresh data
    
    Returns:
        ForecastResponse with complete forecast data
    """
    try:
        # ====================================================================
        # STEP 1: RESOLVE BEACH
        # ====================================================================
        
        logger.info(f"[FORECAST] Resolving beach: {req.beach_names}")
        
        try:
            beach_data = await call_beach_api(req.beach_names)
        except httpx.HTTPError as e:
            logger.error(f"[FORECAST] Beach resolution failed: {e}")
            raise HTTPException(
                status_code=404,
                detail=f"Could not resolve beach: {req.beach_names}"
            )
        
        beach_name = beach_data["beach_name"]
        lat = beach_data["lat"]
        lon = beach_data["lon"]
        facing_azimuth = beach_data.get("facing_azimuth")
        
        logger.info(
            f"[FORECAST] ✅ Beach resolved: {beach_name} "
            f"({lat}, {lon}) source={beach_data.get('source')}"
        )
        
        # Get beach_id from database
        beach_record = await supabase.get_beach_by_name(beach_name)
        if not beach_record:
            logger.error(f"[FORECAST] Beach not found in database: {beach_name}")
            raise HTTPException(
                status_code=404,
                detail=f"Beach not found in database: {beach_name}"
            )
        
        beach_id = beach_record["id"]
        
        # ====================================================================
        # STEP 2: CHECK CACHE (DATE-BASED)
        # ====================================================================
        
        logger.info(f"[FORECAST] Checking cache for beach_id={beach_id}")
        
        cached_forecasts = await supabase.get_forecasts_by_beach_today(beach_id)
        
        if cached_forecasts:
            logger.info(
                f"[FORECAST] ✅ Cache hit: Found {len(cached_forecasts)} "
                f"forecasts from today"
            )
            
            # Convert database records to ForecastPoint objects
            points = []
            for f in cached_forecasts:
                point = ForecastPoint(
                    time=datetime.fromisoformat(f["forecast_time"]),
                    source=f.get("data_source", "stormglass"),  # Correct DB column name
                    waveHeight=f.get("wave_height"),
                    wavePeriod=f.get("wave_period"),
                    waveDirection=f.get("wave_direction"),
                    windSpeed=f.get("wind_speed"),
                    windDirection=f.get("wind_direction"),
                    waterTemperature=f.get("temperature")  # Correct DB column name
                )
                points.append(point)
            
            return ForecastResponse(
                beach_name=beach_name,
                lat=lat,
                lon=lon,
                points=points,
                metadata={
                    "source": "cache",
                    "cached_at": cached_forecasts[0].get("created_at"),
                    "beach_id": beach_id
                }
            )
        
        logger.info("[FORECAST] Cache miss, fetching fresh data from Stormglass")
        
        # ====================================================================
        # STEP 3: REFRESH FORECASTS
        # ====================================================================
        
        # Delete old unsaved forecasts
        deleted_count = await supabase.delete_forecasts_by_beach(beach_id)
        logger.info(f"[FORECAST] Deleted {deleted_count} old unsaved forecasts")
        
        # Calculate temporal boundaries (7 days)
        start = req.start or datetime.now(timezone.utc)
        end = req.end or (start + timedelta(days=7))
        
        # Initialize service with request parameters
        settings = get_settings()
        service = ForecastService(
            lat=lat,
            lon=lon,
            start=start,
            end=end,
            beach_facing_azimuth=facing_azimuth,
            timeout=settings.stormglass_timeout,
        )
        
        # Generate complete forecast response
        response = service.generate(include_debug=False)
        
        # Store forecasts in database
        logger.info(f"[FORECAST] Storing {len(response.points)} forecast points")
        
        for point in response.points:
            forecast_data = {
                "beach_id": beach_id,
                "beach_name": beach_name,
                "forecast_time": point.time.isoformat(),
                "wave_height": point.waveHeight,
                "wave_period": point.wavePeriod,
                "wave_direction": point.waveDirection,
                "wind_speed": point.windSpeed,
                "wind_direction": point.windDirection,
                "temperature": point.waterTemperature,  # Maps to DB column 'temperature'
                "is_saved": False,  # Cache data, not user-saved
                "data_source": point.source  # Maps to DB column 'data_source'
            }
            await supabase.insert_forecast(forecast_data)
        
        logger.info(f"[FORECAST] ✅ Stored {len(response.points)} forecasts")
        
        # Add beach_name and metadata to response
        response_data = {
            "beach_name": beach_name,
            "lat": lat,
            "lon": lon,
            "points": response.points,
            "metadata": {
                "source": "stormglass",
                "beach_id": beach_id
            }
        }
        
        # Only add debug if it exists and is a valid dict (not a Mock)
        if hasattr(response, 'debug') and response.debug is not None and isinstance(response.debug, dict):
            response_data["debug"] = response.debug
        
        return ForecastResponse(**response_data)
        
    except httpx.HTTPStatusError as e:
        logger.exception("Stormglass HTTP error: %s", e.response.status_code)
        if e.response.status_code == 403:
            raise HTTPException(
                status_code=502,
                detail="Stormglass authentication failed. Check API key configuration."
            )
        elif e.response.status_code >= 500:
            raise HTTPException(
                status_code=502,
                detail="Stormglass service temporarily unavailable"
            )
        else:
            raise HTTPException(status_code=502, detail="Stormglass API error")
    except httpx.HTTPError:
        logger.exception("Upstream Stormglass error")
        raise HTTPException(
            status_code=502,
            detail="Upstream forecast provider error"
        )
    except Exception as e:
        logger.exception("forecast_point error")
        raise HTTPException(status_code=500, detail=str(e))