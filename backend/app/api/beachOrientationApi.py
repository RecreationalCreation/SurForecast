from typing import Optional
from fastapi import APIRouter, HTTPException

from app.services.beachOrientationService import BeachOrientation
from app.services.supabase_client import SupabaseClient
from app.schemas.beachOrientationSchema import OrientationRequest, OrientationResponse
from app.config import get_settings

router = APIRouter(prefix="/api/beach", tags=["beach"])


@router.post("/resolve", response_model=OrientationResponse)
async def resolve_beach(req: OrientationRequest):
    """
    Resolve beach orientation (coastline tangent + ocean-facing azimuth).
    Also retrieves the beach name and saves the result to the 'beaches' table in Supabase.
    
    Only saves to DB if confidence is 'high'. Otherwise, returns the data without saving.
    If a record with the same beach name already exists, returns the cached data.
    """
    try:
        settings = get_settings()
        supabase = SupabaseClient(settings.supabase_url, settings.supabase_key)
        
        # 1. Resolve to obtain the beach name
        svc = BeachOrientation()
        result = svc.resolve(req.lat, req.lon)
        beach_name = result.get("beach_name")
        
        # 2. Check if a record with this name already exists
        existing_beach = None
        if beach_name:
            existing_beach = await supabase.get_beach_by_name(beach_name)
        
        if existing_beach:
            # Return cached data from DB
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"✅ Beach found in DB: {existing_beach.get('name')}")
            
            return OrientationResponse(
                lat=existing_beach.get("latitude"),
                lon=existing_beach.get("longitude"),
                facing_azimuth=existing_beach.get("orientation"),
                confidence="high",
                beach_name=existing_beach.get("name"),
                country=existing_beach.get("country"),
                region=existing_beach.get("region"),
                note="Data retrieved from database",
                debug=None,
            )
        
        # 3. If confidence is high, save to DB; otherwise just return
        confidence = result.get("confidence", "low")
        
        if confidence == "high":
            beach_data = {
                "name": result.get("beach_name"),
                "latitude": result.get("lat"),
                "longitude": result.get("lon"),
                "orientation": result.get("facing_azimuth"),
                "country": result.get("country"),
                "region": result.get("region"),
            }
            
            # Save to 'beaches' table using insert_beach
            try:
                await supabase.insert_beach(beach_data)
            except Exception as db_error:
                # Log error but don't fail the request
                import logging
                logger = logging.getLogger(__name__)
                logger.warning(f"⚠️  Failed to save to 'beaches' table: {db_error}")
        
        # Return resolution result
        return OrientationResponse(
            lat=result.get("lat"),
            lon=result.get("lon"),
            facing_azimuth=result.get("facing_azimuth"),
            confidence=result.get("confidence", "low"),
            beach_name=result.get("beach_name"),
            country=result.get("country"),
            region=result.get("region"),
            note=result.get("note"),
            debug=result.get("debug"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))