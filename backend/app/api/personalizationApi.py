"""
Personalization API endpoints:
- SavedForecast CRUD
- FavoriteBeach CRUD
- Personalized score calculation
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from typing import Optional

from app.database import get_db
from app.repositories.saved_forecast import SavedForecastRepository
from app.repositories.favorite_beach import FavoriteBeachRepository
from app.services.personalizationService import PersonalizationService
from app.schemas.personalizationSchema import (
    SavedForecastCreate,
    SavedForecastUpdate,
    SavedForecastResponse,
    SavedForecastListResponse,
    FavoriteBeachCreate,
    FavoriteBeachUpdate,
    FavoriteBeachResponse,
    FavoriteBeachListResponse,
    PopularBeachesResponse,
)

router = APIRouter(prefix="/api/personalization", tags=["personalization"])


# ==================== SavedForecast Endpoints ====================

@router.post("/forecasts/save", response_model=SavedForecastResponse)
async def save_forecast(
    user_id: int = Query(..., gt=0, description="User ID"),
    request: SavedForecastCreate = None,
    db: AsyncSession = Depends(get_db)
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
    db: AsyncSession = Depends(get_db)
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
    saved_forecast_id: int = Query(..., gt=0),
    db: AsyncSession = Depends(get_db)
):
    """Get details of a specific saved forecast."""
    
    repo = SavedForecastRepository(db)
    saved = await repo.get_saved_forecast(saved_forecast_id)
    
    if not saved:
        raise HTTPException(status_code=404, detail="Saved forecast not found")
    
    return SavedForecastResponse.model_validate(saved)


@router.patch("/forecasts/saved/{saved_forecast_id}", response_model=SavedForecastResponse)
async def update_saved_forecast_notes(
    saved_forecast_id: int = Query(..., gt=0),
    request: SavedForecastUpdate = None,
    db: AsyncSession = Depends(get_db)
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
    saved_forecast_id: int = Query(..., gt=0),
    db: AsyncSession = Depends(get_db)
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


# ==================== FavoriteBeach Endpoints ====================

@router.post("/beaches/favorite", response_model=FavoriteBeachResponse)
async def add_favorite_beach(
    user_id: int = Query(..., gt=0, description="User ID"),
    request: FavoriteBeachCreate = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Add a beach to user's favorites.
    
    Optionally enable notifications for when conditions exceed a score threshold.
    
    Args:
        user_id: User ID
        request.beach_id: Beach ID to favorite
        request.notification_enabled: Enable notifications (default: False)
        request.notification_threshold: Min score for notification (0-100, default: 80)
        
    Returns:
        Created FavoriteBeach
        
    Raises:
        409: Already favorited by this user
    """
    
    repo = FavoriteBeachRepository(db)
    
    try:
        favorite = await repo.add_favorite(
            user_id=user_id,
            beach_id=request.beach_id,
            notification_enabled=request.notification_enabled,
            notification_threshold=request.notification_threshold
        )
        await db.commit()
        
        # Reload with relationships
        favorite_detail = await repo.get_favorite_detail(user_id, request.beach_id)
        return FavoriteBeachResponse.model_validate(favorite_detail)
    
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Beach already favorited by this user"
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/beaches/favorites", response_model=FavoriteBeachListResponse)
async def get_favorite_beaches(
    user_id: int = Query(..., gt=0, description="User ID"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all favorite beaches for a user.
    
    Returns paginated list with beach details and notification settings.
    """
    
    repo = FavoriteBeachRepository(db)
    items = await repo.get_user_favorites(
        user_id=user_id,
        limit=limit,
        offset=offset
    )
    total = await repo.count_user_favorites(user_id)
    
    return FavoriteBeachListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[FavoriteBeachResponse.model_validate(item) for item in items]
    )


@router.get("/beaches/favorite/{beach_id}", response_model=FavoriteBeachResponse)
async def get_favorite_beach(
    user_id: int = Query(..., gt=0, description="User ID"),
    beach_id: int = Query(..., gt=0),
    db: AsyncSession = Depends(get_db)
):
    """Get details of a favorite beach including notification settings."""
    
    repo = FavoriteBeachRepository(db)
    favorite = await repo.get_favorite_detail(user_id, beach_id)
    
    if not favorite:
        raise HTTPException(status_code=404, detail="Beach not in favorites")
    
    return FavoriteBeachResponse.model_validate(favorite)


@router.patch("/beaches/favorite/{beach_id}", response_model=FavoriteBeachResponse)
async def update_favorite_beach(
    user_id: int = Query(..., gt=0, description="User ID"),
    beach_id: int = Query(..., gt=0),
    request: FavoriteBeachUpdate = None,
    db: AsyncSession = Depends(get_db)
):
    """Update notification settings for a favorite beach."""
    
    repo = FavoriteBeachRepository(db)
    favorite = await repo.update_notifications(
        user_id=user_id,
        beach_id=beach_id,
        notification_enabled=request.notification_enabled if request.notification_enabled is not None else None,
        notification_threshold=request.notification_threshold
    )
    
    if not favorite:
        raise HTTPException(status_code=404, detail="Beach not in favorites")
    
    await db.commit()
    
    # Reload with relationships
    favorite_detail = await repo.get_favorite_detail(user_id, beach_id)
    return FavoriteBeachResponse.model_validate(favorite_detail)


@router.delete("/beaches/favorite/{beach_id}")
async def remove_favorite_beach(
    user_id: int = Query(..., gt=0, description="User ID"),
    beach_id: int = Query(..., gt=0),
    db: AsyncSession = Depends(get_db)
):
    """Remove a beach from user's favorites."""
    
    repo = FavoriteBeachRepository(db)
    deleted = await repo.remove_favorite(user_id, beach_id)
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Beach not in favorites")
    
    await db.commit()
    
    return {"status": "removed", "beach_id": beach_id}


@router.get("/beaches/check-favorite")
async def is_favorite(
    user_id: int = Query(..., gt=0, description="User ID"),
    beach_id: int = Query(..., gt=0, description="Beach ID"),
    db: AsyncSession = Depends(get_db)
):
    """Quick check: is this beach favorited by user?"""
    
    repo = FavoriteBeachRepository(db)
    is_fav = await repo.is_favorite(user_id, beach_id)
    
    return {"user_id": user_id, "beach_id": beach_id, "is_favorite": is_fav}


@router.get("/beaches/popular", response_model=PopularBeachesResponse)
async def get_popular_beaches(
    min_favorites: int = Query(10, ge=1, description="Minimum favorites to qualify"),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """
    Get beaches favorited by many users.
    
    Useful for recommendations and discovery.
    """
    
    repo = FavoriteBeachRepository(db)
    beaches = await repo.get_beaches_favorited_by_many(
        min_favorites=min_favorites,
        limit=limit
    )
    
    # Count favorites for each beach
    items = []
    for beach in beaches:
        # Get count of favorites
        from sqlalchemy import select, func
        from app.models import FavoriteBeach
        
        query = select(func.count(FavoriteBeach.id)).where(
            FavoriteBeach.beach_id == beach.id
        )
        result = await db.execute(query)
        fav_count = result.scalar()
        
        items.append({
            "id": beach.id,
            "name": beach.name,
            "country": beach.country,
            "region": beach.region,
            "latitude": beach.latitude,
            "longitude": beach.longitude,
            "favorites_count": fav_count
        })
    
    return PopularBeachesResponse(limit=limit, items=items)


# ==================== Personalized Score Endpoints ====================

@router.post("/forecast-score/{forecast_id}")
async def calculate_personalized_score(
    user_id: int = Query(..., gt=0, description="User ID"),
    forecast_id: int = Query(..., gt=0),
    recalculate: bool = Query(False, description="Force recalculation"),
    db: AsyncSession = Depends(get_db)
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
