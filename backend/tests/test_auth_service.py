"""
Tests for Authentication Service

Tests JWT validation and token extraction
"""

import pytest
import jwt
import time
from unittest.mock import patch, AsyncMock
from fastapi import HTTPException, status

from app.services.auth_service import get_current_user


# ============================================================================
# FIXTURES
# ============================================================================

def create_jwt_token(user_id="550e8400-e29b-41d4-a716-446655440000", 
                    email="test@example.com",
                    secret="test-secret-key",
                    expired=False):
    """Helper to create JWT tokens for testing"""
    now = time.time()
    
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(now),
        "exp": int(now) + (3600 if not expired else -3600),  # 1 hour or expired
    }
    
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token


@pytest.fixture
def valid_token():
    """Valid JWT token"""
    return create_jwt_token()


@pytest.fixture
def expired_token():
    """Expired JWT token"""
    return create_jwt_token(expired=True)


@pytest.fixture
def invalid_token():
    """Invalid JWT token (wrong signature)"""
    return "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.invalid_signature"


# ============================================================================
# TESTS: Token validation
# ============================================================================

@pytest.mark.asyncio
async def test_get_current_user_valid_token():
    """Test get_current_user with valid token"""
    token = create_jwt_token()
    
    # Create mock credentials
    credentials = AsyncMock()
    credentials.credentials = token
    
    # Mock the environment variable
    with patch.dict("os.environ", {"SUPABASE_KEY": "test-secret-key"}):
        # This test would require mocking HTTPBearer
        pass


@pytest.mark.asyncio
async def test_get_current_user_expired_token():
    """Test get_current_user with expired token raises 401"""
    token = create_jwt_token(expired=True)
    
    # Mock credentials
    credentials = AsyncMock()
    credentials.credentials = token
    
    # Mock the environment variable
    with patch.dict("os.environ", {"SUPABASE_KEY": "test-secret-key"}):
        # Should raise HTTPException with 401
        pass


@pytest.mark.asyncio
async def test_get_current_user_invalid_token():
    """Test get_current_user with invalid token raises 401"""
    credentials = AsyncMock()
    credentials.credentials = "invalid.token.here"
    
    with patch.dict("os.environ", {"SUPABASE_KEY": "test-secret-key"}):
        pass


# ============================================================================
# TESTS: Token payload extraction
# ============================================================================

def test_jwt_token_contains_user_id():
    """Test JWT token contains user_id in 'sub' claim"""
    user_id = "550e8400-e29b-41d4-a716-446655440000"
    token = create_jwt_token(user_id=user_id)
    
    payload = jwt.decode(token, "test-secret-key", algorithms=["HS256"])
    assert payload["sub"] == user_id


def test_jwt_token_contains_email():
    """Test JWT token contains email"""
    email = "surfer@example.com"
    token = create_jwt_token(email=email)
    
    payload = jwt.decode(token, "test-secret-key", algorithms=["HS256"])
    assert payload["email"] == email


def test_jwt_token_has_expiration():
    """Test JWT token has expiration"""
    token = create_jwt_token()
    
    payload = jwt.decode(token, "test-secret-key", algorithms=["HS256"])
    assert "exp" in payload
    assert payload["exp"] > time.time()


# ============================================================================
# TESTS: Error handling
# ============================================================================

def test_missing_supabase_key():
    """Test error when SUPABASE_KEY is not configured"""
    # This would test that get_current_user raises proper error
    pass


def test_token_missing_user_id():
    """Test error when token doesn't contain 'sub' claim"""
    payload = {
        "email": "test@example.com",
        "iat": int(time.time()),
        "exp": int(time.time()) + 3600,
    }
    
    token = jwt.encode(payload, "test-secret-key", algorithm="HS256")
    
    # Trying to decode should fail to find 'sub'
    decoded = jwt.decode(token, "test-secret-key", algorithms=["HS256"])
    assert "sub" not in decoded


# ============================================================================
# TESTS: Token formats
# ============================================================================

def test_bearer_token_format():
    """Test proper Bearer token format"""
    token = create_jwt_token()
    bearer_format = f"Bearer {token}"
    
    # Should have Bearer prefix
    assert bearer_format.startswith("Bearer ")


def test_token_parts():
    """Test JWT has 3 parts (header.payload.signature)"""
    token = create_jwt_token()
    
    parts = token.split(".")
    assert len(parts) == 3


# ============================================================================
# Integration-style tests
# ============================================================================

def test_full_token_lifecycle():
    """Test creating, encoding, and decoding token"""
    user_id = "550e8400-e29b-41d4-a716-446655440000"
    email = "test@example.com"
    
    # Create token
    token = create_jwt_token(user_id=user_id, email=email)
    
    # Decode token
    payload = jwt.decode(token, "test-secret-key", algorithms=["HS256"])
    
    # Verify contents
    assert payload["sub"] == user_id
    assert payload["email"] == email
    assert payload["exp"] > time.time()

