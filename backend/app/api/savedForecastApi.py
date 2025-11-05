"""
Saved Forecasts API

Handles saved forecast operations:
- GET /api/saved-forecasts: List all saved forecasts for user
- POST /api/saved-forecasts: Save a new forecast
- DELETE /api/saved-forecasts/<id>: Delete a saved forecast

All endpoints require authentication.
"""

import logging
from typing import List
from fastapi import APIRouter, HTTPException, Depends, status
from datetime import datetime

from app.schemas.savedForecastSchema import SavedForecast, SavedForecastCreate, SavedForecastList
from app.services.supabase_client import SupabaseClient
from app.services.auth_service import get_current_user
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/saved-forecasts", tags=["saved-forecasts"])


def get_supabase_client() -> SupabaseClient:
    """Dependency to get Supabase client"""
    settings = get_settings()
    return SupabaseClient(
        url=settings.supabase_url,
        key=settings.supabase_key
    )


@router.get("", response_model=SavedForecastList)
async def list_saved_forecasts(
    user: dict = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
):
    """
    List all saved forecasts for the authenticated user.
    
    Returns:
        SavedForecastList with all saved forecasts ordered by creation date (newest first)
    
    Auth:
        Required: Bearer token in Authorization header
    """
    try:
        user_id = user["sub"]
        logger.info(f"[SAVED-FORECASTS] Listing forecasts for user: {user_id}")
        
        forecasts = await supabase.get_saved_forecasts(user_id)
        
        # Convert to SavedForecast models
        saved_forecasts = []
        for f in forecasts:
            saved_forecast = SavedForecast(
                id=f.get("id"),
                user_id=f.get("user_id"),
                beach_id=f.get("beach_id"),
                beach_name=f.get("beach_name"),
                wave_height=f.get("wave_height"),
                wind_speed=f.get("wind_speed"),
                temperature=f.get("temperature"),
                forecast_date=f.get("forecast_date"),
                created_at=datetime.fromisoformat(f.get("created_at")) if f.get("created_at") else datetime.utcnow()
            )
            saved_forecasts.append(saved_forecast)
        
        logger.info(f"[SAVED-FORECASTS] ✅ Found {len(saved_forecasts)} forecasts for user {user_id}")
        
        return SavedForecastList(
            forecasts=saved_forecasts,
            total=len(saved_forecasts)
        )
        
    except Exception as e:
        logger.error(f"[SAVED-FORECASTS] Error listing forecasts: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("", response_model=SavedForecast, status_code=status.HTTP_201_CREATED)
async def save_forecast(
    body: SavedForecastCreate,
    user: dict = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
):
    """
    Save a new forecast for the authenticated user.
    
    Can be called from:
    1. Chat endpoint: User says "save this forecast"
    2. Manual search: User clicks [+ Save New] and selects a beach
    
    Args:
        body: SavedForecastCreate with beach_id, beach_name, and forecast data
    
    Returns:
        SavedForecast with ID and timestamps
    
    Auth:
        Required: Bearer token in Authorization header
    
    Raises:
        422: Missing required fields (beach_id, beach_name)
        500: Database error
    """
    try:
        user_id = user["sub"]
        logger.info(
            f"[SAVED-FORECASTS] Saving forecast for user {user_id}: "
            f"beach={body.beach_name} (id={body.beach_id})"
        )
        
        # Prepare data for database
        forecast_data = {
            "beach_id": body.beach_id,
            "beach_name": body.beach_name,
            "wave_height": body.wave_height,
            "wind_speed": body.wind_speed,
            "temperature": body.temperature,
            "forecast_date": body.forecast_date.isoformat() if body.forecast_date else None,
        }
        
        # Insert into database
        saved = await supabase.insert_saved_forecast(user_id, forecast_data)
        
        if not saved:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save forecast"
            )
        
        logger.info(
            f"[SAVED-FORECASTS] ✅ Forecast saved: {saved.get('id')} for user {user_id}"
        )
        
        # Convert to response model
        return SavedForecast(
            id=saved.get("id"),
            user_id=saved.get("user_id"),
            beach_id=saved.get("beach_id"),
            beach_name=saved.get("beach_name"),
            wave_height=saved.get("wave_height"),
            wind_speed=saved.get("wind_speed"),
            temperature=saved.get("temperature"),
            forecast_date=saved.get("forecast_date"),
            created_at=datetime.fromisoformat(saved.get("created_at")) if saved.get("created_at") else datetime.utcnow()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[SAVED-FORECASTS] Error saving forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/{forecast_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_forecast(
    forecast_id: str,
    user: dict = Depends(get_current_user),
    supabase: SupabaseClient = Depends(get_supabase_client),
):
    """
    Delete a saved forecast (with ownership validation).
    
    Args:
        forecast_id: ID of the saved forecast to delete
    
    Returns:
        No content (204)
    
    Auth:
        Required: Bearer token in Authorization header
    
    Raises:
        404: Forecast not found or user doesn't own it
        500: Database error
    """
    try:
        user_id = user["sub"]
        logger.info(f"[SAVED-FORECASTS] Deleting forecast {forecast_id} for user {user_id}")
        
        # Delete only if user is the owner
        deleted = await supabase.delete_saved_forecast(forecast_id, user_id)
        
        if not deleted:
            logger.warning(
                f"[SAVED-FORECASTS] Forecast not found or user doesn't own it: {forecast_id}"
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Forecast not found or you don't have permission to delete it"
            )
        
        logger.info(f"[SAVED-FORECASTS] ✅ Forecast deleted: {forecast_id}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[SAVED-FORECASTS] Error deleting forecast: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok", "service": "saved-forecasts"}

