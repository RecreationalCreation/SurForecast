from __future__ import annotations
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ForecastPointOut(BaseModel):
    time: datetime
    swellHeight: Optional[float] = None
    swellPeriod: Optional[float] = None
    swellDirection: Optional[float] = None
    windSpeed: Optional[float] = None
    windDirection: Optional[float] = None
    score: Optional[int] = None
    score_breakdown: Optional[Dict[str, Any]] = None


class ForecastRequest(BaseModel):
    lat: float = Field(..., description="Latitude in decimal degrees")
    lon: float = Field(..., description="Longitude in decimal degrees")
    # optional ISO 8601 date/time; if not provided, use now..now+48h
    start: Optional[datetime] = Field(None, description="Start (UTC) ISO datetime")
    end: Optional[datetime] = Field(None, description="End (UTC) ISO datetime")
    # optionally pass beach orientation to avoid recalculating
    beach_facing_azimuth: Optional[float] = Field(None, description="Precomputed beach facing azimuth in degrees")


class ForecastResponse(BaseModel):
    lat: float
    lon: float
    points: List[ForecastPointOut]
    best_windows: List[Dict[str, Any]] = []
    debug: Optional[Dict[str, Any]] = None