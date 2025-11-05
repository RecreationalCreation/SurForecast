"""
Authentication and User Schemas

Defines Pydantic models for user authentication, profiles, preferences, and subscription data.
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Literal
from datetime import datetime


# ============================================================================
# AUTH SCHEMAS
# ============================================================================

class LoginRequest(BaseModel):
    """User login request"""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., min_length=6, description="User password")


class RegisterRequest(BaseModel):
    """User registration request"""
    email: EmailStr = Field(..., description="User email")
    password: str = Field(..., min_length=6, description="User password")
    username: Optional[str] = Field(None, description="Optional username")


class AuthResponse(BaseModel):
    """Authentication response from Supabase"""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    user: "UserData"


class UserData(BaseModel):
    """User data from Supabase"""
    id: str = Field(..., description="User UUID")
    email: str = Field(..., description="User email")
    email_confirmed_at: Optional[datetime] = None
    created_at: datetime = Field(..., description="Account creation date")


# ============================================================================
# USER PROFILE SCHEMAS
# ============================================================================

class UserPreferences(BaseModel):
    """User preferences for AI personalization"""
    skill_level: Literal["beginner", "intermediate", "advanced"] = Field(
        default="beginner",
        description="Surfer skill level"
    )
    wind_preference: Literal["windy", "non-windy"] = Field(
        default="non-windy",
        description="Preference for windy or non-windy conditions"
    )
    wave_height_min: float = Field(
        default=0.5,
        ge=0.0,
        description="Minimum preferred wave height in meters"
    )
    wave_height_max: float = Field(
        default=2.5,
        ge=0.0,
        description="Maximum preferred wave height in meters"
    )
    preferred_region: Optional[str] = Field(
        default="Lisbon, Portugal",
        description="Preferred region for searching beaches"
    )

    class Config:
        schema_extra = {
            "example": {
                "skill_level": "intermediate",
                "wind_preference": "non-windy",
                "wave_height_min": 1.0,
                "wave_height_max": 2.5,
                "preferred_region": "Lisbon, Portugal"
            }
        }


class UserProfile(BaseModel):
    """Complete user profile with preferences"""
    id: str = Field(..., description="User UUID")
    email: str = Field(..., description="User email")
    username: Optional[str] = Field(None, description="User username")
    created_at: datetime = Field(..., description="Account creation date")
    preferences: UserPreferences = Field(
        default_factory=UserPreferences,
        description="User preferences for AI context"
    )

    class Config:
        schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "surfer@example.com",
                "username": "surfer123",
                "created_at": "2025-11-05T10:00:00Z",
                "preferences": {
                    "skill_level": "intermediate",
                    "wind_preference": "non-windy",
                    "wave_height_min": 1.0,
                    "wave_height_max": 2.5,
                    "preferred_region": "Lisbon, Portugal"
                }
            }
        }


class UpdateProfileRequest(BaseModel):
    """Update profile/preferences request"""
    username: Optional[str] = None
    skill_level: Optional[Literal["beginner", "intermediate", "advanced"]] = None
    wind_preference: Optional[Literal["windy", "non-windy"]] = None
    wave_height_min: Optional[float] = Field(None, ge=0.0)
    wave_height_max: Optional[float] = Field(None, ge=0.0)
    preferred_region: Optional[str] = None


# ============================================================================
# SAVED FORECASTS SCHEMAS
# ============================================================================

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


# ============================================================================
# USAGE & SUBSCRIPTION SCHEMAS
# ============================================================================

class SubscriptionInfo(BaseModel):
    """User subscription information"""
    plan: Literal["free", "pro"] = Field(
        default="free",
        description="Subscription plan"
    )
    requests_limit: int = Field(
        default=500,
        description="Monthly API request limit"
    )
    requests_used: int = Field(
        default=0,
        ge=0,
        description="Requests used this month"
    )

    class Config:
        schema_extra = {
            "example": {
                "plan": "free",
                "requests_limit": 500,
                "requests_used": 42
            }
        }


class UsageStats(BaseModel):
    """User usage statistics"""
    chat_messages: int = Field(default=0, ge=0, description="Total chat messages sent")
    saved_beaches: int = Field(default=0, ge=0, description="Total saved beaches")
    requests_used: int = Field(default=0, ge=0, description="Requests used this month")
    requests_limit: int = Field(default=500, ge=0, description="Monthly API request limit")

    class Config:
        schema_extra = {
            "example": {
                "chat_messages": 15,
                "saved_beaches": 4,
                "requests_used": 42,
                "requests_limit": 500
            }
        }


# ============================================================================
# API RESPONSE SCHEMAS
# ============================================================================

class ApiResponse(BaseModel):
    """Generic API response wrapper"""
    success: bool = Field(..., description="Success status")
    message: Optional[str] = None
    data: Optional[dict] = None


class ApiError(BaseModel):
    """API error response"""
    error: str = Field(..., description="Error message")
    status_code: int = Field(..., description="HTTP status code")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

