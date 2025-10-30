from __future__ import annotations
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ForecastPoint(BaseModel):
    """
    Represents a persisted forecast point with raw numerical data from Stormglass.
    
    Contains:
    - Temporal: time, valid_at, forecast_time
    - Wave data: waveHeight, wavePeriod, waveDirection, swell*
    - Wind data: windSpeed, windDirection
    - Temperature: water and air temperature
    - Metadata: source, is_persistent
    
    Note: No scoring, categorization, or personalization fields.
    Those are handled by the AI model layer.
    """
    time: datetime
    
    # Temporal
    valid_at: Optional[datetime] = None
    forecast_time: Optional[datetime] = None
    
    # Source metadata
    source: Optional[str] = None
    is_persistent: Optional[bool] = False
    
    # Raw numerical data from Stormglass
    waveHeight: Optional[float] = None
    wavePeriod: Optional[float] = None
    waveDirection: Optional[float] = None
    
    swellHeight: Optional[float] = None
    swellPeriod: Optional[float] = None
    swellDirection: Optional[float] = None
    
    windSpeed: Optional[float] = None
    windDirection: Optional[float] = None
    
    waterTemperature: Optional[float] = None
    airTemperature: Optional[float] = None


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
    points: List[ForecastPoint]
    metadata: Optional[Dict[str, Any]] = None
    debug: Optional[Dict[str, Any]] = None