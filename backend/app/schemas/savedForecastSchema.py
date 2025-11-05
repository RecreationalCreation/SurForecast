"""
Saved Forecasts Schemas

Defines request and response models for the saved forecasts API.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class SavedForecastCreate(BaseModel):
    """Create saved forecast request"""
    beach_id: str = Field(..., description="Beach ID from database")
    beach_name: str = Field(..., description="Beach name")
    wave_height: Optional[float] = Field(None, description="Wave height in meters")
    wind_speed: Optional[float] = Field(None, description="Wind speed in km/h")
    temperature: Optional[float] = Field(None, description="Water temperature in Celsius")
    forecast_date: Optional[datetime] = Field(None, description="Forecast date")

    class Config:
        schema_extra = {
            "example": {
                "beach_id": "carcavelos",
                "beach_name": "Carcavelos",
                "wave_height": 1.5,
                "wind_speed": 15,
                "temperature": 18,
                "forecast_date": "2025-11-05T10:00:00Z"
            }
        }


class SavedForecast(BaseModel):
    """Saved forecast response"""
    id: str = Field(..., description="Saved forecast ID")
    user_id: str = Field(..., description="User UUID")
    beach_id: str = Field(..., description="Beach ID")
    beach_name: str = Field(..., description="Beach name")
    wave_height: Optional[float] = None
    wind_speed: Optional[float] = None
    temperature: Optional[float] = None
    forecast_date: Optional[datetime] = None
    created_at: datetime = Field(..., description="When saved")

    class Config:
        schema_extra = {
            "example": {
                "id": "12345",
                "user_id": "550e8400-e29b-41d4-a716-446655440000",
                "beach_id": "carcavelos",
                "beach_name": "Carcavelos",
                "wave_height": 1.5,
                "wind_speed": 15,
                "temperature": 18,
                "forecast_date": "2025-11-05T10:00:00Z",
                "created_at": "2025-11-05T10:05:00Z"
            }
        }


class SavedForecastList(BaseModel):
    """List of saved forecasts"""
    forecasts: List[SavedForecast] = Field(..., description="List of saved forecasts")
    total: int = Field(..., description="Total number of saved forecasts")

