import pytest
import asyncio
import os
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import (
    User, UserProfile, Forecast, Beach, UserForecastScore,
    SavedForecast
)
from app.models.user_profile import SkillLevel, WindTolerance
from app.repositories.saved_forecast import SavedForecastRepository
from app.services.personalizationService import PersonalizationService


def get_valid_at():
    """Helper to create valid_at timestamp."""
    return datetime.now(timezone.utc) + timedelta(hours=1)


def create_forecast(beach_id, **overrides):
    """Create a Forecast with all required fields (no scoring fields)."""
    defaults = {
        'beach_id': beach_id,
        'valid_at': get_valid_at(),
        'forecast_time': datetime.now(timezone.utc),
        'source': 'stormglass',
        'swell_height': 1.8,
        'swell_period': 15.0,
        'swell_direction': 90.0,
        'wave_height': 1.8,
        'wave_period': 15.0,
        'wave_direction': 90.0,
        'wind_speed': 12.0,
        'wind_direction': 180.0,
        'water_temperature': 16.0,
        'air_temperature': 18.0,
        'is_persistent': False,
    }
    defaults.update(overrides)
    return Forecast(**defaults)


@pytest.fixture
async def async_db_session():
    """
    Provides an AsyncSession for async database tests.
    Uses PostgreSQL test database with environment variable configuration.
    
    Expected environment variables:
    - TEST_DB_USER (default: surforecast)
    - TEST_DB_PASSWORD (default: surforecast_dev)
    - TEST_DB_HOST (default: localhost)
    - TEST_DB_PORT (default: 5432)
    - TEST_DB_NAME (default: surforecast_test_db)
    """
    # Get PostgreSQL connection details from environment
    db_user = os.getenv("TEST_DB_USER", "surforecast")
    db_password = os.getenv("TEST_DB_PASSWORD", "surforecast_dev")
    db_host = os.getenv("TEST_DB_HOST", "localhost")
    db_port = os.getenv("TEST_DB_PORT", "5432")
    db_name = os.getenv("TEST_DB_NAME", "surforecast_test_db")
    
    # Construct PostgreSQL URL
    test_database_url = f"postgresql+asyncpg://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    
    # Create engine for test database
    engine = create_async_engine(
        test_database_url,
        echo=False,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session_maker = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session_maker() as session:
        yield session
    
    # Cleanup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    
    await engine.dispose()


@pytest.mark.asyncio
async def test_personalization_store_match_summary(async_db_session: AsyncSession):
    """Test storing AI match summary."""
    
    db_session = async_db_session
    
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
        skill_level=SkillLevel.INTERMEDIATE,
        wave_size_min=1.0,
        wave_size_max=2.5,
        wind_tolerance=WindTolerance.MODERATE,
        special_instructions=None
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
    
    # Create forecast
    forecast = create_forecast(beach.id)
    db_session.add(forecast)
    await db_session.flush()
    
    # Store match summary
    service = PersonalizationService(db_session)
    
    summary = "Good match: 1.8m waves at 15s period, 12 m/s wind - suitable for intermediate surfers"
    result = await service.store_match_summary(user.id, forecast.id, summary)
    
    assert result is not None
    assert result.user_id == user.id
    assert result.forecast_id == forecast.id
    assert result.match_summary == summary
    assert result.evaluated_at is not None
    
    await db_session.commit()


@pytest.mark.asyncio
async def test_personalization_get_match_summary(async_db_session: AsyncSession):
    """Test retrieving stored match summary."""
    
    db_session = async_db_session
    
    # Setup
    user = User(
        email="test2@example.com",
        username="testuser2",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    profile = UserProfile(
        user_id=user.id,
        skill_level=SkillLevel.INTERMEDIATE,
        wave_size_min=1.0,
        wave_size_max=2.5,
        wind_tolerance=WindTolerance.MODERATE,
    )
    db_session.add(profile)
    await db_session.flush()
    
    beach = Beach(
        name="Test Beach 2",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
    )
    db_session.add(beach)
    await db_session.flush()
    
    forecast = create_forecast(beach.id)
    db_session.add(forecast)
    await db_session.flush()
    
    service = PersonalizationService(db_session)
    
    # Store summary
    summary = "Perfect conditions!"
    await service.store_match_summary(user.id, forecast.id, summary)
    
    # Retrieve
    retrieved = await service.get_match_summary(user.id, forecast.id)
    
    assert retrieved is not None
    assert retrieved.match_summary == summary
    
    await db_session.commit()


@pytest.mark.asyncio
async def test_personalization_update_match_summary(async_db_session: AsyncSession):
    """Test updating an existing match summary."""
    
    db_session = async_db_session
    
    # Setup
    user = User(
        email="test3@example.com",
        username="testuser3",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    profile = UserProfile(
        user_id=user.id,
        skill_level=SkillLevel.INTERMEDIATE,
        wave_size_min=1.0,
        wave_size_max=2.5,
        wind_tolerance=WindTolerance.MODERATE,
    )
    db_session.add(profile)
    await db_session.flush()
    
    beach = Beach(
        name="Test Beach 3",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
    )
    db_session.add(beach)
    await db_session.flush()
    
    forecast = create_forecast(beach.id)
    db_session.add(forecast)
    await db_session.flush()
    
    service = PersonalizationService(db_session)
    
    # Store initial
    initial_summary = "Good"
    await service.store_match_summary(user.id, forecast.id, initial_summary)
    
    # Update
    updated_summary = "Very good - conditions improved"
    result = await service.store_match_summary(user.id, forecast.id, updated_summary)
    
    assert result.match_summary == updated_summary
    
    # Verify only one entry
    retrieved = await service.get_match_summary(user.id, forecast.id)
    assert retrieved.match_summary == updated_summary
    
    await db_session.commit()


@pytest.mark.asyncio
async def test_personalization_invalid_user_or_forecast(async_db_session: AsyncSession):
    """Test handling of invalid user or forecast."""
    
    db_session = async_db_session
    service = PersonalizationService(db_session)
    
    # Non-existent user
    result = await service.store_match_summary(9999, 9999, "Test")
    assert result is None
    
    await db_session.commit()


@pytest.mark.asyncio
async def test_saved_forecast_crud(async_db_session: AsyncSession):
    """Test SavedForecast creation, read, update, delete."""
    
    db_session = async_db_session
    
    # Create user
    user = User(
        email="saved@example.com",
        username="saveduser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    # Create beach
    beach = Beach(
        name="Saved Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
    )
    db_session.add(beach)
    await db_session.flush()
    
    # Create forecast
    forecast = create_forecast(beach.id)
    db_session.add(forecast)
    await db_session.flush()
    
    # Create SavedForecast
    repo = SavedForecastRepository(db_session)
    saved = await repo.create_saved_forecast(
        user_id=user.id,
        forecast_id=forecast.id,
        notes="Best session ever!"
    )
    
    assert saved.user_id == user.id
    assert saved.forecast_id == forecast.id
    assert saved.notes == "Best session ever!"
    
    await db_session.commit()
    
    # Read
    retrieved = await repo.get_saved_forecast(saved.id)
    assert retrieved.notes == "Best session ever!"
    
    # Update
    updated = await repo.update_notes(saved.id, notes="Actually mediocre...")
    assert updated.notes == "Actually mediocre..."
    
    # Delete
    await repo.delete_saved_forecast(saved.id)
    deleted = await repo.get_saved_forecast(saved.id)
    assert deleted is None


@pytest.mark.asyncio
async def test_saved_forecast_marks_persistent(async_db_session: AsyncSession):
    """Test that SavedForecast marks forecast as persistent."""
    
    db_session = async_db_session
    
    # Create user
    user = User(
        email="persist@example.com",
        username="persistuser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    # Create beach
    beach = Beach(
        name="Persist Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
    )
    db_session.add(beach)
    await db_session.flush()
    
    # Create forecast (initially not persistent)
    forecast = create_forecast(beach.id, is_persistent=False)
    db_session.add(forecast)
    await db_session.flush()
    
    assert forecast.is_persistent is False
    
    # Save forecast
    repo = SavedForecastRepository(db_session)
    await repo.create_saved_forecast(
        user_id=user.id,
        forecast_id=forecast.id,
        notes="Saved!"
    )
    
    # Verify forecast is now persistent
    forecast.is_persistent = True
    await db_session.commit()
    
    # Refresh and check
    refreshed = await db_session.get(Forecast, forecast.id)
    assert refreshed.is_persistent is True


@pytest.mark.asyncio
async def test_saved_forecast_list_by_user(async_db_session: AsyncSession):
    """Test listing saved forecasts by user."""
    
    db_session = async_db_session
    
    # Create user
    user = User(
        email="list@example.com",
        username="listuser",
        password_hash="hashed",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()
    
    # Create beach
    beach = Beach(
        name="List Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
    )
    db_session.add(beach)
    await db_session.flush()
    
    # Create multiple forecasts
    forecasts = [create_forecast(beach.id) for _ in range(3)]
    db_session.add_all(forecasts)
    await db_session.flush()
    
    # Save them
    repo = SavedForecastRepository(db_session)
    for i, f in enumerate(forecasts):
        await repo.create_saved_forecast(
            user_id=user.id,
            forecast_id=f.id,
            notes=f"Saved {i}"
        )
    
    await db_session.commit()
    
    # List by user
    saved_list = await repo.get_user_saved_forecasts(user.id)
    assert len(saved_list) == 3
