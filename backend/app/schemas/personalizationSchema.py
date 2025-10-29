"""
Schemas for SavedForecast and FavoriteBeach endpoints.
"""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app.schemas.forecastSchema import ForecastResponse
from app.schemas.beachOrientationSchema import BeachResponse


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


# FavoriteBeach Schemas
class FavoriteBeachCreate(BaseModel):
    """Request to add a favorite beach."""
    beach_id: int = Field(..., gt=0)
    notification_enabled: bool = Field(False)
    notification_threshold: int = Field(80, ge=0, le=100)


class FavoriteBeachUpdate(BaseModel):
    """Request to update notification settings."""
    notification_enabled: Optional[bool] = None
    notification_threshold: Optional[int] = Field(None, ge=0, le=100)


class FavoriteBeachResponse(BaseModel):
    """Response for a favorite beach."""
    id: int
    user_id: int
    beach_id: int
    added_at: datetime
    notification_enabled: bool
    notification_threshold: int
    beach: Optional[BeachResponse] = None
    
    class Config:
        from_attributes = True


class FavoriteBeachListResponse(BaseModel):
    """Response for list of favorite beaches."""
    total: int
    limit: int
    offset: int
    items: list[FavoriteBeachResponse]


# Popular Beaches Response
class PopularBeachResponse(BaseModel):
    """Popular beach (by favorites count)."""
    id: int
    name: str
    country: str
    region: Optional[str]
    latitude: float
    longitude: float
    favorites_count: int
    
    class Config:
        from_attributes = True


class PopularBeachesResponse(BaseModel):
    """Response for popular beaches list."""
    limit: int
    items: list[PopularBeachResponse]
