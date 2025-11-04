"""
Integration test for flexible beach search

Demonstrates real-world usage where:
- User searches for "Carcavelos" 
- Database has "Praia de Carcavelos"
- Search should find the beach via partial match
"""

import pytest
from unittest.mock import Mock
from app.services.supabase_client import SupabaseClient


@pytest.fixture
def mock_supabase_with_carcavelos():
    """Mock Supabase client with Praia de Carcavelos in database"""
    mock_client = Mock()
    mock_client.table = Mock(return_value=mock_client)
    mock_client.select = Mock(return_value=mock_client)
    mock_client.eq = Mock(return_value=mock_client)
    mock_client.ilike = Mock(return_value=mock_client)
    mock_client.limit = Mock(return_value=mock_client)
    
    # Database has "Praia de Carcavelos"
    beach_data = {
        "id": 42,
        "name": "Praia de Carcavelos",
        "latitude": 38.6764,
        "longitude": -9.3378,
        "country": "Portugal",
        "region": "Lisboa",
        "facing_azimuth": 270.0,
        "confidence": "HIGH",
        "osm_id": 987654321,
        "created_at": "2025-11-04T12:00:00Z"
    }
    
    # Exact match fails (searching "Carcavelos", DB has "Praia de Carcavelos")
    mock_response_exact = Mock()
    mock_response_exact.data = []
    
    # Partial match succeeds
    mock_response_partial = Mock()
    mock_response_partial.data = [beach_data]
    
    mock_client.execute.side_effect = [
        mock_response_exact,
        mock_response_partial
    ]
    
    return mock_client


@pytest.mark.asyncio
async def test_search_carcavelos_finds_praia_de_carcavelos(mock_supabase_with_carcavelos):
    """
    Real-world scenario:
    - User types: "Carcavelos"
    - Database contains: "Praia de Carcavelos"
    - Expected: Beach should be found via partial match
    """
    valid_jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    client = SupabaseClient(url="http://test", key=valid_jwt)
    client.client = mock_supabase_with_carcavelos
    
    # User searches for "Carcavelos"
    result = await client.get_beach_by_name("Carcavelos")
    
    # Should find "Praia de Carcavelos"
    assert result is not None, "Beach should be found via partial match"
    assert result["name"] == "Praia de Carcavelos"
    assert result["id"] == 42
    assert result["latitude"] == 38.6764
    assert result["longitude"] == -9.3378
    
    # Verify search strategy
    # 1. Should try exact match first
    mock_supabase_with_carcavelos.eq.assert_called_with("name", "Carcavelos")
    
    # 2. Should fallback to partial match
    mock_supabase_with_carcavelos.ilike.assert_called_with("name", "%Carcavelos%")


@pytest.mark.asyncio
async def test_search_luz_finds_praia_da_luz():
    """
    Another real-world scenario:
    - User types: "Luz"
    - Database contains: "Praia da Luz"
    - Expected: Beach should be found
    """
    mock_client = Mock()
    mock_client.table = Mock(return_value=mock_client)
    mock_client.select = Mock(return_value=mock_client)
    mock_client.eq = Mock(return_value=mock_client)
    mock_client.ilike = Mock(return_value=mock_client)
    mock_client.limit = Mock(return_value=mock_client)
    
    beach_data = {
        "id": 1,
        "name": "Praia da Luz",
        "latitude": 37.0869,
        "longitude": -8.7293,
        "country": "Portugal",
        "region": "Algarve"
    }
    
    # Exact match fails
    mock_response_exact = Mock()
    mock_response_exact.data = []
    
    # Partial match succeeds
    mock_response_partial = Mock()
    mock_response_partial.data = [beach_data]
    
    mock_client.execute.side_effect = [
        mock_response_exact,
        mock_response_partial
    ]
    
    valid_jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    client = SupabaseClient(url="http://test", key=valid_jwt)
    client.client = mock_client
    
    result = await client.get_beach_by_name("Luz")
    
    assert result is not None
    assert result["name"] == "Praia da Luz"
    mock_client.ilike.assert_called_with("name", "%Luz%")


@pytest.mark.asyncio
async def test_exact_match_still_works():
    """
    Ensure exact matches still work without triggering partial search
    """
    mock_client = Mock()
    mock_client.table = Mock(return_value=mock_client)
    mock_client.select = Mock(return_value=mock_client)
    mock_client.eq = Mock(return_value=mock_client)
    mock_client.ilike = Mock(return_value=mock_client)
    mock_client.limit = Mock(return_value=mock_client)
    
    beach_data = {
        "id": 1,
        "name": "Praia de Carcavelos",
        "latitude": 38.6764,
        "longitude": -9.3378,
    }
    
    # Exact match succeeds immediately
    mock_response = Mock()
    mock_response.data = [beach_data]
    mock_client.execute.return_value = mock_response
    
    valid_jwt = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    client = SupabaseClient(url="http://test", key=valid_jwt)
    client.client = mock_client
    
    result = await client.get_beach_by_name("Praia de Carcavelos")
    
    assert result is not None
    assert result["name"] == "Praia de Carcavelos"
    
    # Should only call exact match, NOT partial
    mock_client.eq.assert_called_once_with("name", "Praia de Carcavelos")
    mock_client.ilike.assert_not_called()
