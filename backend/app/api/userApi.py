"""
User Profile API

Handles user profile operations:
- GET /api/user/profile: Get user profile and preferences
- PUT /api/user/profile: Update user profile/preferences
- GET /api/user/usage: Get usage statistics

All endpoints require authentication.
"""

import logging
from fastapi import APIRouter, HTTPException, Depends, status
from datetime import datetime

from app.schemas.authSchema import (
    UserProfile,
    UserPreferences,
    UpdateProfileRequest,
    UsageStats,
)
from app.services.supabase_client import SupabaseClient
from app.services.auth_service import get_current_user
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/user", tags=["user"])


def get_supabase_client() -> SupabaseClient:
    """Dependency to get Supabase client"""
    settings = get_settings()
    return SupabaseClient(
        url=settings.supabase_url,
        key=settings.supabase_key
    )


@router.get("/profile", response_model=UserProfile)
async def get_user_profile(
    user: dict = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
):
    """
    Get user profile with preferences.
    
    Returns:
        UserProfile with all user info and preferences
    
    Auth:
        Required: Bearer token in Authorization header
    """
    try:
        user_id = user["sub"]
        email = user.get("email", "")
        
        logger.info(f"[USER-PROFILE] Fetching profile for user: {user_id}")
        
        # Get user profile
        user_record = await supabase.get_user(user_id)
        
        if not user_record:
            logger.warning(f"[USER-PROFILE] User not found: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User profile not found"
            )
        
        # Get preferences
        preferences_record = await supabase.get_user_preferences(user_id)
        
        # Build preferences object with defaults
        preferences = UserPreferences(
            skill_level=preferences_record.get("skill_level", "beginner") if preferences_record else "beginner",
            wind_preference=preferences_record.get("wind_preference", "non-windy") if preferences_record else "non-windy",
            wave_height_min=preferences_record.get("wave_height_min", 0.5) if preferences_record else 0.5,
            wave_height_max=preferences_record.get("wave_height_max", 2.5) if preferences_record else 2.5,
            preferred_region=preferences_record.get("preferred_region", "Lisbon, Portugal") if preferences_record else "Lisbon, Portugal",
        )
        
        profile = UserProfile(
            id=user_record.get("id", user_id),
            email=user_record.get("email", email),
            username=user_record.get("username"),
            created_at=datetime.fromisoformat(user_record.get("created_at")) if user_record.get("created_at") else datetime.utcnow(),
            preferences=preferences,
        )
        
        logger.info(f"[USER-PROFILE] ✅ Profile retrieved for user {user_id}")
        return profile
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[USER-PROFILE] Error fetching profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.put("/profile", response_model=UserProfile)
async def update_user_profile(
    body: UpdateProfileRequest,
    user: dict = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
):
    """
    Update user profile and preferences.
    
    Args:
        body: UpdateProfileRequest with optional fields to update
    
    Returns:
        Updated UserProfile
    
    Auth:
        Required: Bearer token in Authorization header
    """
    try:
        user_id = user["sub"]
        email = user.get("email", "")
        
        logger.info(f"[USER-PROFILE] Updating profile for user: {user_id}")
        
        # Prepare preferences update
        prefs_update = {}
        if body.skill_level:
            prefs_update["skill_level"] = body.skill_level
        if body.wind_preference:
            prefs_update["wind_preference"] = body.wind_preference
        if body.wave_height_min is not None:
            prefs_update["wave_height_min"] = body.wave_height_min
        if body.wave_height_max is not None:
            prefs_update["wave_height_max"] = body.wave_height_max
        if body.preferred_region:
            prefs_update["preferred_region"] = body.preferred_region
        
        # Update preferences
        if prefs_update:
            await supabase.upsert_user_preferences(user_id, prefs_update)
            logger.info(f"[USER-PROFILE] Preferences updated: {prefs_update}")
        
        # Get updated profile
        user_record = await supabase.get_user(user_id)
        preferences_record = await supabase.get_user_preferences(user_id)
        
        preferences = UserPreferences(
            skill_level=preferences_record.get("skill_level", "beginner") if preferences_record else "beginner",
            wind_preference=preferences_record.get("wind_preference", "non-windy") if preferences_record else "non-windy",
            wave_height_min=preferences_record.get("wave_height_min", 0.5) if preferences_record else 0.5,
            wave_height_max=preferences_record.get("wave_height_max", 2.5) if preferences_record else 2.5,
            preferred_region=preferences_record.get("preferred_region", "Lisbon, Portugal") if preferences_record else "Lisbon, Portugal",
        )
        
        profile = UserProfile(
            id=user_record.get("id", user_id),
            email=user_record.get("email", email),
            username=user_record.get("username"),
            created_at=datetime.fromisoformat(user_record.get("created_at")) if user_record.get("created_at") else datetime.utcnow(),
            preferences=preferences,
        )
        
        logger.info(f"[USER-PROFILE] ✅ Profile updated for user {user_id}")
        return profile
        
    except Exception as e:
        logger.error(f"[USER-PROFILE] Error updating profile: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/usage", response_model=UsageStats)
async def get_usage_stats(
    user: dict = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
):
    """
    Get user usage statistics.
    
    Returns:
        UsageStats with chat messages, saved beaches, and requests used
    
    Auth:
        Required: Bearer token in Authorization header
    
    Note:
        For MVP, returns mock data. In production, will track from usage logs table.
    """
    try:
        user_id = user["sub"]
        logger.info(f"[USER-USAGE] Fetching usage stats for user: {user_id}")
        
        # TODO: Implement actual usage tracking from usage_logs table
        # For now, return mock data
        
        usage = UsageStats(
            chat_messages=0,
            saved_beaches=0,
            requests_used=0,
            requests_limit=500,
        )
        
        logger.info(f"[USER-USAGE] ✅ Usage stats retrieved for user {user_id}")
        return usage
        
    except Exception as e:
        logger.error(f"[USER-USAGE] Error fetching usage stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "user"}

