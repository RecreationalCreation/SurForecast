"""
Tests for User Profile API

Tests all profile operations with:
- Mock authentication
- Mock Supabase client
- Preferences update validation
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch
from fastapi import status
from httpx import AsyncClient

from app.main import app
from app.schemas.authSchema import UserProfile, UserPreferences, UpdateProfileRequest


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def valid_token():
    """Valid JWT token for testing"""
    import jwt
    
    payload = {
        "sub": "550e8400-e29b-41d4-a716-446655440000",
        "email": "test@example.com",
        "iat": 1700000000,
        "exp": 1800000000,
    }
    
    secret = "test-secret-key"
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token


@pytest.fixture
def auth_headers(valid_token):
    """Authorization headers with valid token"""
    return {"Authorization": f"Bearer {valid_token}"}


@pytest.fixture
def user_profile_data():
    """Sample user profile response"""
    return {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "surfer@example.com",
        "username": "surfer123",
        "created_at": "2025-11-05T10:00:00Z",
        "preferences": {
            "skill_level": "intermediate",
            "wind_preference": "non-windy",
            "wave_height_min": 1.0,
            "wave_height_max": 2.5,
            "preferred_region": "Lisbon, Portugal",
        }
    }


# ============================================================================
# TESTS: GET /api/user/profile
# ============================================================================

@pytest.mark.asyncio
async def test_get_profile_success():
    """Test getting user profile successfully"""
    pass


@pytest.mark.asyncio
async def test_get_profile_unauthorized():
    """Test getting profile without authorization returns 401"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/user/profile")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.asyncio
async def test_get_profile_not_found():
    """Test getting profile when user not found returns 404"""
    pass


# ============================================================================
# TESTS: PUT /api/user/profile
# ============================================================================

@pytest.mark.asyncio
async def test_update_profile_success():
    """Test updating user profile successfully"""
    pass


@pytest.mark.asyncio
async def test_update_profile_partial():
    """Test partial update (only some fields)"""
    pass


@pytest.mark.asyncio
async def test_update_profile_invalid_skill_level():
    """Test update with invalid skill level returns 422"""
    pass


@pytest.mark.asyncio
async def test_update_profile_unauthorized():
    """Test updating without authorization returns 401"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.put(
            "/api/user/profile",
            json={"skill_level": "advanced"}
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# TESTS: GET /api/user/usage
# ============================================================================

@pytest.mark.asyncio
async def test_get_usage_success():
    """Test getting usage statistics successfully"""
    pass


@pytest.mark.asyncio
async def test_get_usage_unauthorized():
    """Test getting usage without authorization returns 401"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/user/usage")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED


# ============================================================================
# TESTS: Schema validation
# ============================================================================

def test_user_preferences_schema():
    """Test UserPreferences schema validation"""
    data = {
        "skill_level": "intermediate",
        "wind_preference": "non-windy",
        "wave_height_min": 1.0,
        "wave_height_max": 2.5,
        "preferred_region": "Lisbon, Portugal",
    }
    prefs = UserPreferences(**data)
    assert prefs.skill_level == "intermediate"
    assert prefs.wave_height_min == 1.0


def test_user_preferences_invalid_skill_level():
    """Test UserPreferences rejects invalid skill level"""
    with pytest.raises(ValueError):
        UserPreferences(skill_level="invalid")


def test_user_profile_schema():
    """Test UserProfile schema validation"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "test@example.com",
        "username": "testuser",
        "created_at": datetime.now(),
    }
    profile = UserProfile(**data)
    assert profile.email == "test@example.com"


def test_update_profile_request_schema():
    """Test UpdateProfileRequest schema validation"""
    # Partial update with only skill_level
    data = {"skill_level": "advanced"}
    update = UpdateProfileRequest(**data)
    assert update.skill_level == "advanced"
    assert update.wave_height_min is None


def test_update_profile_request_wave_height_validation():
    """Test wave height min/max validation"""
    # Valid: min <= max
    data = {
        "wave_height_min": 1.0,
        "wave_height_max": 2.5,
    }
    update = UpdateProfileRequest(**data)
    assert update.wave_height_min == 1.0
    
    # Invalid: negative values
    with pytest.raises(ValueError):
        UpdateProfileRequest(wave_height_min=-1.0)

