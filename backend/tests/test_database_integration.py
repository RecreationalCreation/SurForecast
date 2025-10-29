"""
Example tests for database integration.

These tests demonstrate how to:
- Use AsyncSession with repositories
- Test CRUD operations
- Work with relationships
"""

import pytest
from pytest_asyncio import fixture
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import User, UserProfile, Beach
from app.models.user_profile import SurfStyle, SkillLevel
from app.repositories import UserRepository, BeachRepository


@fixture
async def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    AsyncSessionLocal = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    
    async with AsyncSessionLocal() as session:
        yield session
    
    await engine.dispose()


@pytest.mark.asyncio
async def test_user_creation(db_session: AsyncSession):
    """Test creating a user."""
    repo = UserRepository(db_session)
    
    user = await repo.create(
        email="test@example.com",
        username="testuser",
        password_hash="hashed_password",
        is_active=True,
    )
    
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    await repo.commit()


@pytest.mark.asyncio
async def test_user_get_by_email(db_session: AsyncSession):
    """Test retrieving user by email."""
    repo = UserRepository(db_session)
    
    # Create user
    created_user = await repo.create(
        email="find@example.com",
        username="findme",
        password_hash="hashed",
        is_active=True,
    )
    await repo.commit()
    
    # Find user
    found_user = await repo.get_by_email("find@example.com")
    
    assert found_user is not None
    assert found_user.email == "find@example.com"
    assert found_user.id == created_user.id


@pytest.mark.asyncio
async def test_user_profile_relationship(db_session: AsyncSession):
    """Test user-profile one-to-one relationship."""
    user_repo = UserRepository(db_session)
    
    # Create user with profile
    user = await user_repo.create(
        email="profile@example.com",
        username="profileuser",
        password_hash="hashed",
        is_active=True,
    )
    
    # Manually add profile
    profile = UserProfile(
        user_id=user.id,
        surf_style=SurfStyle.SURF,
        skill_level=SkillLevel.ADVANCED,
        min_wave_height=1.0,
        max_wave_height=3.0,
    )
    db_session.add(profile)
    await user_repo.commit()
    
    # Verify relationship
    user_with_profile = await user_repo.get_by_id(user.id)
    await db_session.refresh(user_with_profile, ["profile"])
    
    assert user_with_profile.profile is not None
    assert user_with_profile.profile.skill_level == SkillLevel.ADVANCED


@pytest.mark.asyncio
async def test_beach_creation(db_session: AsyncSession):
    """Test creating a beach."""
    repo = BeachRepository(db_session)
    
    beach = await repo.create(
        name="Praia da Costa",
        country="Portugal",
        region="Aveiro",
        latitude=40.5,
        longitude=-8.7,
        beach_facing_azimuth=90.0,
    )
    
    assert beach.id is not None
    assert beach.name == "Praia da Costa"
    await repo.commit()


@pytest.mark.asyncio
async def test_beach_get_by_coordinates(db_session: AsyncSession):
    """Test retrieving beach by coordinates."""
    repo = BeachRepository(db_session)
    
    # Create beach
    created = await repo.create(
        name="Test Beach",
        country="Portugal",
        latitude=40.5,
        longitude=-8.7,
    )
    await repo.commit()
    
    # Find by coordinates
    found = await repo.get_by_coordinates(40.5, -8.7)
    
    assert found is not None
    assert found.id == created.id


@pytest.mark.asyncio
async def test_beach_search_by_name(db_session: AsyncSession):
    """Test searching beaches by name."""
    repo = BeachRepository(db_session)
    
    # Create multiple beaches
    await repo.create(name="Praia da Costa", country="Portugal", latitude=40.5, longitude=-8.7)
    await repo.create(name="Praia da Barra", country="Portugal", latitude=40.6, longitude=-8.6)
    await repo.create(name="Praia de Mira", country="Portugal", latitude=40.4, longitude=-8.8)
    await repo.commit()
    
    # Search
    results = await repo.search_by_name("Costa")
    
    assert len(results) == 1
    assert results[0].name == "Praia da Costa"
    
    # Search with wildcard
    results = await repo.search_by_name("Praia")
    assert len(results) == 3


@pytest.mark.asyncio
async def test_beach_get_by_country(db_session: AsyncSession):
    """Test getting beaches by country."""
    repo = BeachRepository(db_session)
    
    # Create beaches in different countries
    await repo.create(name="Beach PT 1", country="Portugal", latitude=40.5, longitude=-8.7)
    await repo.create(name="Beach PT 2", country="Portugal", latitude=40.6, longitude=-8.6)
    await repo.create(name="Beach ES 1", country="Spain", latitude=43.0, longitude=-8.0)
    await repo.commit()
    
    # Get by country
    portuguese = await repo.get_by_country("Portugal")
    spanish = await repo.get_by_country("Spain")
    
    assert len(portuguese) == 2
    assert len(spanish) == 1
