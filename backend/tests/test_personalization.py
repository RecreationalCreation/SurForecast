"""
Tests for personalization features:
- PersonalizationService (scoring calculation)
- SavedForecast CRUD
- FavoriteBeach CRUD
"""

import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    User, UserProfile, Forecast, Beach, UserForecastScore,
    SavedForecast, FavoriteBeach
)
from app.models.user_profile import (
    SurfStyle, SkillLevel, PreferredWave, WindTolerance,
    TimeOfDay, CrowdTolerance
)
from app.repositories.saved_forecast import SavedForecastRepository
from app.repositories.favorite_beach import FavoriteBeachRepository
from app.services.personalizationService import PersonalizationService


# Helper to create valid_at
def get_valid_at():
    return datetime.now(timezone.utc) + timedelta(hours=1)


# Helper to create a complete Forecast (all NOT NULL fields)
def create_forecast(beach_id, **overrides):
    """Create a Forecast with all required fields."""
    defaults = {
        'beach_id': beach_id,
        'valid_at': get_valid_at(),
        'source': 'noaa',
        'swell_height': 1.8,
        'wave_height': 1.8,
        'wave_period': 15.0,
        'wave_direction': 90.0,
        'wind_speed': 12.0,
        'wind_direction': 180.0,
        'water_temperature': 16.0,
        'air_temperature': 18.0,
        'wave_height_category': 'medium',
        'wave_period_category': 'medium',
        'wind_speed_category': 'moderate',
        'wave_alignment': 'frontal',
        'wind_alignment': 'onshore',
        'base_score': 75.0,
        'wind_quality': 'moderate',
        'crowd_level': 3,
    }
    defaults.update(overrides)
    return Forecast(**defaults)


@pytest.mark.asyncio
async def test_personalization_service_calculate_score(db_session: AsyncSession):
    """Test personalized score calculation."""
    
    # Create user with profile
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    profile = UserProfile(
        user_id=user.id,
        surf_style=SurfStyle.SURF,
        skill_level=SkillLevel.INTERMEDIATE,
        preferred_wave=PreferredWave.MEDIUM,
        wind_tolerance=WindTolerance.MODERATE,
        preferred_time_of_day=TimeOfDay.MORNING,
        crowd_tolerance=CrowdTolerance.MODERATE,
        min_wave_height=1.0,
        max_wave_height=2.5
    )
    db_session.add(profile)
    await db_session.flush()
    
    # Create beach
    beach = Beach(
        name="Test Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
        beach_facing_azimuth=90.0
    )
    db_session.add(beach)
    await db_session.flush()
    
    # Create forecast with good conditions using helper
    forecast = create_forecast(beach.id)
    db_session.add(forecast)
    await db_session.flush()
    
    # Calculate score
    service = PersonalizationService(db_session)
    score = await service.calculate_and_cache_score(user.id, forecast.id)
    
    assert score is not None
    assert 0 <= score.personalized_score <= 100
    assert score.personalization_factor > 0
    assert score.score_breakdown is not None
    assert "wave_height_match" in score.score_breakdown
    assert "wind_assessment" in score.score_breakdown


@pytest.mark.asyncio
async def test_personalization_service_caching(db_session: AsyncSession):
    """Test that scores are cached and reused."""
    
    # Setup user, profile, beach, forecast (same as above)
    user = User(
        email="cache@example.com",
        username="cacheuser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    profile = UserProfile(
        user_id=user.id,
        surf_style=SurfStyle.WINDSURF,
        skill_level=SkillLevel.ADVANCED,
        preferred_wave=PreferredWave.LARGE,
        wind_tolerance=WindTolerance.ANY,
        min_wave_height=2.0,
        max_wave_height=4.0
    )
    db_session.add(profile)
    await db_session.flush()
    
    beach = Beach(
        name="Cache Beach",
        country="Portugal",
        latitude=41.0,
        longitude=-9.0
    )
    db_session.add(beach)
    await db_session.flush()
    
    forecast = create_forecast(beach.id, swell_height=3.0, wave_height=3.0, swell_period=18.0, wind_speed=20.0)
    db_session.add(forecast)
    await db_session.flush()
    
    service = PersonalizationService(db_session)
    
    # First calculation
    score1 = await service.calculate_and_cache_score(user.id, forecast.id)
    score1_value = score1.personalized_score
    score1_time = score1.calculated_at
    
    # Second call should return cached
    score2 = await service.calculate_and_cache_score(user.id, forecast.id)
    score2_value = score2.personalized_score
    score2_time = score2.calculated_at
    
    # Values should be identical
    assert score1_value == score2_value
    assert score1_time == score2_time
    
    # Force recalculate
    score3 = await service.calculate_and_cache_score(
        user.id,
        forecast.id,
        recalculate=True
    )
    # Should still have same value but different time
    assert score3.personalized_score == score1_value


@pytest.mark.asyncio
async def test_saved_forecast_crud(db_session: AsyncSession):
    """Test SavedForecast creation, read, update, delete."""
    
    # Create test data
    user = User(
        email="saved@example.com",
        username="saveduser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    beach = Beach(
        name="Saved Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7
    )
    db_session.add(beach)
    await db_session.flush()
    
    forecast = create_forecast(beach.id, swell_height=2.0, wave_height=2.0, swell_period=15.0, wind_speed=10.0)
    db_session.add(forecast)
    await db_session.flush()
    
    repo = SavedForecastRepository(db_session)
    
    # CREATE
    saved = await repo.create_saved_forecast(
        user_id=user.id,
        forecast_id=forecast.id,
        notes="Great conditions!"
    )
    assert saved.id is not None
    assert saved.user_id == user.id
    assert saved.forecast_id == forecast.id
    assert saved.notes == "Great conditions!"
    
    # Verify parent forecast marked as persistent
    forecast = await db_session.get(Forecast, forecast.id)
    assert forecast.is_persistent == True
    
    # READ
    saved_detail = await repo.get_saved_forecast(saved.id)
    assert saved_detail is not None
    assert saved_detail.notes == "Great conditions!"
    
    # UPDATE
    updated = await repo.update_notes(saved.id, "Updated note")
    assert updated.notes == "Updated note"
    
    # LIST
    all_saved = await repo.get_user_saved_forecasts(user.id)
    assert len(all_saved) == 1
    
    count = await repo.count_user_saves(user.id)
    assert count == 1
    
    # DELETE
    deleted = await repo.delete_saved_forecast(saved.id)
    assert deleted == True
    
    # Verify cleanup
    all_saved_after = await repo.get_user_saved_forecasts(user.id)
    assert len(all_saved_after) == 0


@pytest.mark.asyncio
async def test_favorite_beach_crud(db_session: AsyncSession):
    """Test FavoriteBeach creation, read, update, delete."""
    
    # Create test data
    user = User(
        email="fav@example.com",
        username="favuser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    beach = Beach(
        name="Favorite Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7
    )
    db_session.add(beach)
    await db_session.flush()
    
    repo = FavoriteBeachRepository(db_session)
    
    # CREATE
    favorite = await repo.add_favorite(
        user_id=user.id,
        beach_id=beach.id,
        notification_enabled=True,
        notification_threshold=75
    )
    assert favorite.id is not None
    assert favorite.user_id == user.id
    assert favorite.beach_id == beach.id
    assert favorite.notification_enabled == True
    assert favorite.notification_threshold == 75
    
    # READ - Check if favorite
    is_fav = await repo.is_favorite(user.id, beach.id)
    assert is_fav == True
    
    # READ - Detail
    fav_detail = await repo.get_favorite_detail(user.id, beach.id)
    assert fav_detail is not None
    assert fav_detail.notification_threshold == 75
    
    # LIST
    all_favs = await repo.get_user_favorites(user.id)
    assert len(all_favs) == 1
    
    count = await repo.count_user_favorites(user.id)
    assert count == 1
    
    # UPDATE - Notifications
    updated = await repo.update_notifications(
        user_id=user.id,
        beach_id=beach.id,
        notification_enabled=False,
        notification_threshold=90
    )
    assert updated.notification_enabled == False
    assert updated.notification_threshold == 90
    
    # DELETE
    deleted = await repo.remove_favorite(user.id, beach.id)
    assert deleted == True
    
    # Verify cleanup
    is_fav_after = await repo.is_favorite(user.id, beach.id)
    assert is_fav_after == False


@pytest.mark.asyncio
async def test_favorite_beach_notifications_list(db_session: AsyncSession):
    """Test retrieving only favorites with notifications enabled."""
    
    user = User(
        email="notif@example.com",
        username="notifuser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    # Create 3 beaches
    beach1 = Beach(name="Beach1", country="PT", latitude=40.5, longitude=-8.7)
    beach2 = Beach(name="Beach2", country="PT", latitude=40.6, longitude=-8.6)
    beach3 = Beach(name="Beach3", country="PT", latitude=40.7, longitude=-8.5)
    db_session.add_all([beach1, beach2, beach3])
    await db_session.flush()
    
    repo = FavoriteBeachRepository(db_session)
    
    # Add favorites: 2 with notifications, 1 without
    await repo.add_favorite(user.id, beach1.id, notification_enabled=True, notification_threshold=80)
    await repo.add_favorite(user.id, beach2.id, notification_enabled=False)
    await repo.add_favorite(user.id, beach3.id, notification_enabled=True, notification_threshold=70)
    
    # Get only notified favorites
    notified = await repo.get_notification_enabled_favorites(user.id)
    
    assert len(notified) == 2
    # Should be sorted by threshold DESC
    assert notified[0].notification_threshold == 80
    assert notified[1].notification_threshold == 70
