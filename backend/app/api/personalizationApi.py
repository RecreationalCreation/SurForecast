"""
Personalization API endpoints:
- SavedForecast CRUD
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from typing import Optional

from app.database import get_session
from app.repositories.saved_forecast import SavedForecastRepository
from app.services.personalizationService import PersonalizationService
from app.schemas.personalizationSchema import (
    SavedForecastCreate,
    SavedForecastUpdate,
    SavedForecastResponse,
    SavedForecastListResponse,
)

router = APIRouter(prefix="/api/personalization", tags=["personalization"])


# ==================== SavedForecast Endpoints ====================

@router.post("/forecasts/save", response_model=SavedForecastResponse)
async def save_forecast(
    user_id: int = Query(..., gt=0, description="User ID"),
    request: SavedForecastCreate = None,
    db: AsyncSession = Depends(get_session)
):
    """
    Save a forecast for later reference.
    
    - Marks parent forecast as persistent (won't auto-delete)
    - Stores optional user notes
    
    Args:
        user_id: User ID
        request.forecast_id: Forecast ID to save
        request.notes: Optional notes about this forecast
        
    Returns:
        Created SavedForecast
        
    Raises:
        404: User or forecast not found
        409: Already saved by this user
    """
    
    repo = SavedForecastRepository(db)
    
    try:
        saved = await repo.create_saved_forecast(
            user_id=user_id,
            forecast_id=request.forecast_id,
            notes=request.notes
        )
        await db.commit()
        
        # Reload with relationships
        saved_detail = await repo.get_saved_forecast(saved.id)
        return SavedForecastResponse.model_validate(saved_detail)
    
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Forecast already saved by this user"
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/forecasts/saved", response_model=SavedForecastListResponse)
async def get_saved_forecasts(
    user_id: int = Query(..., gt=0, description="User ID"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_session)
):
    """
    Get all forecasts saved by a user.
    
    Returns paginated list with forecast details.
    """
    
    repo = SavedForecastRepository(db)
    items = await repo.get_user_saved_forecasts(
        user_id=user_id,
        limit=limit,
        offset=offset
    )
    total = await repo.count_user_saves(user_id)
    
    return SavedForecastListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[SavedForecastResponse.model_validate(item) for item in items]
    )


@router.get("/forecasts/saved/{saved_forecast_id}", response_model=SavedForecastResponse)
async def get_saved_forecast(
    saved_forecast_id: int = Path(..., gt=0),
    db: AsyncSession = Depends(get_session)
):
    """Get details of a specific saved forecast."""
    
    repo = SavedForecastRepository(db)
    saved = await repo.get_saved_forecast(saved_forecast_id)
    
    if not saved:
        raise HTTPException(status_code=404, detail="Saved forecast not found")
    
    return SavedForecastResponse.model_validate(saved)


@router.patch("/forecasts/saved/{saved_forecast_id}", response_model=SavedForecastResponse)
async def update_saved_forecast_notes(
    saved_forecast_id: int = Path(..., gt=0),
    request: SavedForecastUpdate = None,
    db: AsyncSession = Depends(get_session)
):
    """Update notes on a saved forecast."""
    
    repo = SavedForecastRepository(db)
    saved = await repo.update_notes(saved_forecast_id, request.notes)
    
    if not saved:
        raise HTTPException(status_code=404, detail="Saved forecast not found")
    
    await db.commit()
    
    # Reload with relationships
    saved_detail = await repo.get_saved_forecast(saved.id)
    return SavedForecastResponse.model_validate(saved_detail)


@router.delete("/forecasts/saved/{saved_forecast_id}")
async def delete_saved_forecast(
    saved_forecast_id: int = Path(..., gt=0),
    db: AsyncSession = Depends(get_session)
):
    """
    Delete a saved forecast.
    
    Note: Only deletes the SavedForecast record.
    Parent Forecast is only marked non-persistent if no other SavedForecast refs exist.
    """
    
    repo = SavedForecastRepository(db)
    deleted = await repo.delete_saved_forecast(saved_forecast_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Saved forecast not found")
    
    await db.commit()
    
    return {"status": "deleted", "saved_forecast_id": saved_forecast_id}


# ==================== Personalized Score Endpoints ====================

@router.post("/forecast-score/{forecast_id}")
async def calculate_personalized_score(
    user_id: int = Query(..., gt=0, description="User ID"),
    forecast_id: int = Path(..., gt=0),
    recalculate: bool = Query(False, description="Force recalculation"),
    db: AsyncSession = Depends(get_session)
):
    """
    Calculate or retrieve cached personalized score for a forecast.
    
    Combines:
    - Base physical forecast data (wave, wind, temperature)
    - User preferences (skill level, wave preference, wind tolerance, etc)
    - Environmental factors (crowd, time of day)
    
    Response includes:
    - personalized_score (0-100): Final score
    - personalization_factor: Multiplier components
    - score_breakdown: Individual component scores
    
    Args:
        user_id: User ID
        forecast_id: Forecast ID
        recalculate: Ignore cache and recalculate
        
    Returns:
        Personalized score details
        
    Raises:
        404: User or forecast not found
    """
    
    service = PersonalizationService(db)
    score = await service.calculate_and_cache_score(
        user_id=user_id,
        forecast_id=forecast_id,
        recalculate=recalculate
    )
    
    if not score:
        raise HTTPException(
            status_code=404,
            detail="User or forecast not found"
        )
    
    return {
        "user_id": user_id,
        "forecast_id": forecast_id,
        "personalized_score": round(score.personalized_score, 2),
        "personalization_factor": round(score.personalization_factor, 3),
        "score_breakdown": score.score_breakdown,
        "calculated_at": score.calculated_at
    }
