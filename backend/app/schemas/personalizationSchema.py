"""
Schemas for SavedForecast endpoints.
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app.schemas.forecastSchema import ForecastResponse


# SavedForecast Schemas
class SavedForecastCreate(BaseModel):
    """Request to save a forecast."""
    forecast_id: int = Field(..., gt=0)
    notes: Optional[str] = Field(None, max_length=500)


class SavedForecastUpdate(BaseModel):
    """Request to update saved forecast notes."""
    notes: str = Field(..., max_length=500)


class SavedForecastResponse(BaseModel):
    """Response for a saved forecast."""
    id: int
    user_id: int
    forecast_id: int
    saved_at: datetime
    notes: Optional[str]
    forecast: Optional[ForecastResponse] = None
    
    class Config:
        from_attributes = True


class SavedForecastListResponse(BaseModel):
    """Response for list of saved forecasts."""
    total: int
    limit: int
    offset: int
    items: list[SavedForecastResponse]
