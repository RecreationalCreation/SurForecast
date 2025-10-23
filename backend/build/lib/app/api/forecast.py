from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException
import logging
import httpx

from app.services import forecast as fc
from app.schemas.forecast import ForecastRequest, ForecastResponse, ForecastPointOut
from app.config import get_settings

router = APIRouter(prefix="/api/forecast", tags=["forecast"])
logger = logging.getLogger(__name__)
_settings = get_settings()


@router.post("/point", response_model=ForecastResponse)
async def forecast_point(req: ForecastRequest):
    """
    Fetch Stormglass, normalize, score and return hourly points with best windows.
    """
    try:
        start = req.start or datetime.now(timezone.utc)
        end = req.end or (start + timedelta(hours=48))
        raw = await fc.fetch_stormglass_raw(req.lat, req.lon, start, end)
        points = fc.normalize_stormglass(raw)
        # score points
        for p in points:
            fc.score_point(p, req.beach_facing_azimuth)
        best = fc.compute_best_windows(points)  # uses settings defaults if not provided
        out_points = [ForecastPointOut(**p.dict()) for p in points]
        return ForecastResponse(
            lat=req.lat,
            lon=req.lon,
            points=out_points,
            best_windows=best,
            debug={"fetched_from_cache": None},
        )
    except httpx.HTTPError:
        logger.exception("Upstream Stormglass error")
        raise HTTPException(status_code=502, detail="Upstream forecast provider error")
    except Exception as e:
        logger.exception("forecast_point error")
        raise HTTPException(status_code=500, detail=str(e))