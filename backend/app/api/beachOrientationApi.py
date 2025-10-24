from typing import Optional
from fastapi import APIRouter, HTTPException

from app.services.beachOrientationService import BeachOrientation
from app.schemas.beachOrientationSchema import OrientationRequest, OrientationResponse

router = APIRouter(prefix="/api/beach", tags=["beach"])


@router.post("/resolve", response_model=OrientationResponse)
async def resolve_beach(req: OrientationRequest):
    """
    Resolve beach orientation (coastline tangent + ocean-facing azimuth).
    Uses the OrientationRequest/OrientationResponse Pydantic schemas from app.schemas.orientation.
    """
    try:
        svc = BeachOrientation()
        result = svc.resolve(req.lat, req.lon)
        # Map service dict to schema model (OrientationResponse expects lat/lon/..., debug is optional)
        return OrientationResponse(
            lat=result.get("lat"),
            lon=result.get("lon"),
            facing_azimuth=result.get("facing_azimuth"),
            confidence=result.get("confidence", "low"),
            note=result.get("note"),
            debug=result.get("debug"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))