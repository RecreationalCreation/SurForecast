from __future__ import annotations
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ForecastPoint(BaseModel):
    """
    Represents a persisted forecast point with raw numerical data from Stormglass.
    
    Contains:
    - Temporal: time, valid_at, forecast_time
    - Wave data: waveHeight, wavePeriod, waveDirection
    - Wind data: windSpeed, windDirection
    - Temperature: water and air temperature
    - Metadata: source, is_persistent
    
    Note: No scoring, categorization, or personalization fields.
    Those are handled by the AI model layer.
    """
    time: datetime
    
    # Source metadata
    source: Optional[str] = None
    
    # Raw numerical data from Stormglass
    waveHeight: Optional[float] = None
    wavePeriod: Optional[float] = None
    waveDirection: Optional[float] = None
    
    windSpeed: Optional[float] = None
    windDirection: Optional[float] = None

    waterTemperature: Optional[float] = None


class ForecastRequest(BaseModel):
    """
    Request model for forecast retrieval with intelligent caching.
    
    Accepts a list of beach name variations to resolve the beach,
    then returns cached forecasts if available (same day), or
    fetches fresh data from Stormglass.
    """
    beach_names: List[str] = Field(
        ...,
        description="List of beach name variations to try",
        min_items=1,
        example=["Praia da Luz", "Luz Beach", "Luz"]
    )
    # optional ISO 8601 date/time; if not provided, use now..now+7days
    start: Optional[datetime] = Field(None, description="Start (UTC) ISO datetime")
    end: Optional[datetime] = Field(None, description="End (UTC) ISO datetime")


class ForecastResponse(BaseModel):
    """
    Response model for forecast data.
    
    Includes beach information, forecast points, and metadata
    about the data source (cached vs fresh).
    """
    beach_name: Optional[str] = Field(None, description="Beach name (optional in service layer)")
    lat: float = Field(..., description="Latitude")
    lon: float = Field(..., description="Longitude")
    points: List[ForecastPoint] = Field(..., description="Forecast data points")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")
    debug: Optional[Dict[str, Any]] = Field(None, description="Debug information")