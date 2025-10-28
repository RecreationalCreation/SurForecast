from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException
import logging
import httpx

from app.services.forecastService import ForecastService
from app.schemas.forecastSchema import ForecastRequest, ForecastResponse
from app.config import get_settings

router = APIRouter(prefix="/api/forecast", tags=["forecast"])
logger = logging.getLogger(__name__)
_settings = get_settings()


@router.post("/point", response_model=ForecastResponse)
async def forecast_point(req: ForecastRequest):
    """
    Fetch Stormglass data, normalize, and categorize conditions objectively.
    Returns neutral, descriptive data without subjective quality judgments.
    """
    try:
        # Calculate temporal boundaries
        start = req.start or datetime.now(timezone.utc)
        end = req.end or (start + timedelta(hours=48))
        
        # Initialize service with request parameters
        service = ForecastService(
            lat=req.lat,
            lon=req.lon,
            start=start,
            end=end,
            beach_facing_azimuth=req.beach_facing_azimuth,
            timeout=_settings.stormglass_timeout,
        )
        
        # Generate complete forecast response
        response = service.generate(include_debug=False)
        
        return response
        
    except httpx.HTTPStatusError as e:
        logger.exception("Stormglass HTTP error: %s", e.response.status_code)
        if e.response.status_code == 403:
            raise HTTPException(status_code=502, detail="Stormglass authentication failed. Check API key configuration.")
        elif e.response.status_code >= 500:
            raise HTTPException(status_code=502, detail="Stormglass service temporarily unavailable")
        else:
            raise HTTPException(status_code=502, detail="Stormglass API error")
    except httpx.HTTPError:
        logger.exception("Upstream Stormglass error")
        raise HTTPException(status_code=502, detail="Upstream forecast provider error")
    except Exception as e:
        logger.exception("forecast_point error")
        raise HTTPException(status_code=500, detail=str(e))