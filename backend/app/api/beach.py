from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.orientation import resolve_beach_orientation

router = APIRouter(prefix="/api/beach", tags=["beach"])

class BeachResolveRequest(BaseModel):
    lat: float = Field(..., description="Latitude in decimal degrees")
    lon: float = Field(..., description="Longitude in decimal degrees")

class BeachResolveResponse(BaseModel):
    lat: float
    lon: float
    facing_azimuth: Optional[float] = None
    confidence: str
    debug: Optional[dict] = None

@router.post("/resolve", response_model=BeachResolveResponse)
async def resolve_beach(req: BeachResolveRequest):
    try:
        result = resolve_beach_orientation(req.lat, req.lon)
        # map result keys to response model; orientation service returns confidence/debug
        return BeachResolveResponse(
            lat=result.get("lat"),
            lon=result.get("lon"),
            facing_azimuth=result.get("facing_azimuth"),
            confidence=result.get("confidence", "low"),
            debug=result.get("debug"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))