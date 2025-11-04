"""
Unit tests for new SupabaseClient methods

Tests the three new methods added for forecast caching:
- get_beach_by_name()
- delete_forecasts_by_beach()
- get_forecasts_by_beach_today()
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, AsyncMock, patch
from app.services.supabase_client import SupabaseClient, SupabaseClientError


@pytest.fixture
def mock_supabase_client():
    """Create a mock Supabase client"""
    mock_client = Mock()
    mock_client.table = Mock(return_value=mock_client)
    mock_client.select = Mock(return_value=mock_client)
    mock_client.eq = Mock(return_value=mock_client)
    mock_client.ilike = Mock(return_value=mock_client)
    mock_client.gte = Mock(return_value=mock_client)
    mock_client.lte = Mock(return_value=mock_client)
    mock_client.limit = Mock(return_value=mock_client)
    mock_client.order = Mock(return_value=mock_client)
    mock_client.delete = Mock(return_value=mock_client)
    # execute() is synchronous in the real Supabase client
    mock_client.execute = Mock()
    return mock_client


@pytest.fixture
def supabase_client_with_mock(mock_supabase_client):
    """Create SupabaseClient with mocked underlying client"""
    # Use a valid JWT format key to pass validation
    # This is a dummy JWT token in the format header.payload.signature
    valid_jwt_key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    client = SupabaseClient(url="http://test", key=valid_jwt_key)
    client.client = mock_supabase_client
    return client


@pytest.fixture
def sample_beach_data():
    """Sample beach data for testing"""
    return {
        "id": 1,
        "name": "Praia da Luz",
        "latitude": 37.0869,
        "longitude": -8.7293,
        "country": "Portugal",
        "region": "Algarve",
        "facing_azimuth": 245.0,
        "confidence": "high",
        "osm_id": 123456789,
        "created_at": "2025-11-04T00:00:00Z"
    }


@pytest.fixture
def sample_forecast_data():
    """Sample forecast data for testing"""
    today = datetime.now(timezone.utc)
    return [
        {
            "id": 1,
            "beach_id": 1,
            "beach_name": "Praia da Luz",
            "forecast_time": (today + timedelta(hours=i)).isoformat(),
            "wave_height": 1.5 + i * 0.1,
            "wave_period": 10.0,
            "wave_direction": 270.0,
            "wind_speed": 5.0,
            "wind_direction": 180.0,
            "water_temperature": 18.0,
            "is_saved": False,
            "created_at": today.isoformat(),
            "source": "stormglass"
        }
        for i in range(24)
    ]


@pytest.mark.asyncio
class TestGetBeachByName:
    """Tests for get_beach_by_name() method"""
    
    async def test_get_beach_by_name_found(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_beach_data
    ):
        """Test successful beach retrieval by name"""
        mock_response = Mock()
        mock_response.data = [sample_beach_data]
        mock_supabase_client.execute.return_value = mock_response
        
        result = await supabase_client_with_mock.get_beach_by_name("Praia da Luz")
        
        assert result is not None
        assert result["name"] == "Praia da Luz"
        assert result["latitude"] == 37.0869
        assert result["longitude"] == -8.7293
        
        # Verify correct query was made
        mock_supabase_client.table.assert_called_with("beaches")
        mock_supabase_client.eq.assert_called_with("name", "Praia da Luz")
        mock_supabase_client.limit.assert_called_with(1)
    
    async def test_get_beach_by_name_not_found(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test beach not found returns None"""
        mock_response = Mock()
        mock_response.data = []
        mock_supabase_client.execute.return_value = mock_response
        
        result = await supabase_client_with_mock.get_beach_by_name("Nonexistent Beach")
        
        assert result is None
    
    async def test_get_beach_by_name_multiple_results(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_beach_data
    ):
        """Test that only first result is returned when multiple matches"""
        beach_data_2 = sample_beach_data.copy()
        beach_data_2["id"] = 2
        
        mock_response = Mock()
        mock_response.data = [sample_beach_data, beach_data_2]
        mock_supabase_client.execute.return_value = mock_response
        
        result = await supabase_client_with_mock.get_beach_by_name("Praia da Luz")
        
        # Should return first result
        assert result["id"] == 1
    
    async def test_get_beach_by_name_error_handling(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test error handling in get_beach_by_name"""
        mock_supabase_client.execute.side_effect = Exception("Database error")
        
        result = await supabase_client_with_mock.get_beach_by_name("Praia da Luz")
        
        # Should return None on error
        assert result is None


@pytest.mark.asyncio
class TestDeleteForecastsByBeach:
    """Tests for delete_forecasts_by_beach() method"""
    
    async def test_delete_forecasts_by_beach_success(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test successful forecast deletion"""
        mock_response = Mock()
        mock_response.data = [{"id": 1}, {"id": 2}, {"id": 3}]  # 3 deleted
        mock_supabase_client.execute.return_value = mock_response
        
        deleted_count = await supabase_client_with_mock.delete_forecasts_by_beach(1)
        
        assert deleted_count == 3
        
        # Verify correct query was made
        mock_supabase_client.table.assert_called_with("forecasts")
        mock_supabase_client.delete.assert_called_once()
        # Should filter by beach_id and is_saved=False
        assert mock_supabase_client.eq.call_count == 2
    
    async def test_delete_forecasts_no_records(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test deletion when no records exist"""
        mock_response = Mock()
        mock_response.data = []
        mock_supabase_client.execute.return_value = mock_response
        
        deleted_count = await supabase_client_with_mock.delete_forecasts_by_beach(1)
        
        assert deleted_count == 0
    
    async def test_delete_forecasts_error_handling(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test error handling in delete_forecasts_by_beach"""
        mock_supabase_client.execute.side_effect = Exception("Database error")
        
        with pytest.raises(SupabaseClientError) as exc_info:
            await supabase_client_with_mock.delete_forecasts_by_beach(1)
        
        assert "Falha ao deletar previsões" in str(exc_info.value)


@pytest.mark.asyncio
class TestGetForecastsByBeachToday:
    """Tests for get_forecasts_by_beach_today() method"""
    
    async def test_get_forecasts_by_beach_today_found(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_forecast_data
    ):
        """Test successful retrieval of today's forecasts"""
        mock_response = Mock()
        mock_response.data = sample_forecast_data
        mock_supabase_client.execute.return_value = mock_response
        
        forecasts = await supabase_client_with_mock.get_forecasts_by_beach_today(1)
        
        assert len(forecasts) == 24
        assert all(f["beach_id"] == 1 for f in forecasts)
        
        # Verify correct query was made
        mock_supabase_client.table.assert_called_with("forecasts")
        mock_supabase_client.eq.assert_called_with("beach_id", 1)
        # Should have date filters (gte and lte)
        assert mock_supabase_client.gte.call_count == 1
        assert mock_supabase_client.lte.call_count == 1
        # Should order by forecast_time
        mock_supabase_client.order.assert_called_with("forecast_time", desc=False)
    
    async def test_get_forecasts_by_beach_today_not_found(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test when no forecasts exist for today"""
        mock_response = Mock()
        mock_response.data = []
        mock_supabase_client.execute.return_value = mock_response
        
        forecasts = await supabase_client_with_mock.get_forecasts_by_beach_today(1)
        
        assert forecasts == []
    
    async def test_get_forecasts_by_beach_today_date_filtering(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_forecast_data
    ):
        """Test that date filtering is correct"""
        today = datetime.now(timezone.utc).date()
        
        mock_response = Mock()
        mock_response.data = sample_forecast_data
        mock_supabase_client.execute.return_value = mock_response
        
        await supabase_client_with_mock.get_forecasts_by_beach_today(1)
        
        # Verify date range calls
        calls = mock_supabase_client.gte.call_args_list + mock_supabase_client.lte.call_args_list
        
        # Should have both start and end of today
        assert any(str(today) in str(call) for call in calls)
    
    async def test_get_forecasts_by_beach_today_error_handling(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test error handling in get_forecasts_by_beach_today"""
        mock_supabase_client.execute.side_effect = Exception("Database error")
        
        with pytest.raises(SupabaseClientError) as exc_info:
            await supabase_client_with_mock.get_forecasts_by_beach_today(1)
        
        assert "Falha ao buscar previsões de hoje" in str(exc_info.value)


@pytest.mark.asyncio
class TestMockMode:
    """Tests for mock mode behavior"""
    
    async def test_get_beach_by_name_mock_mode(self):
        """Test get_beach_by_name in mock mode"""
        mock_provider = Mock()
        mock_provider.get_beach_by_name = Mock(return_value={"id": 1, "name": "Test Beach"})
        
        client = SupabaseClient(use_mock=True, mock_provider=mock_provider)
        
        result = await client.get_beach_by_name("Test Beach")
        
        assert result["name"] == "Test Beach"
        mock_provider.get_beach_by_name.assert_called_with("Test Beach")
    
    async def test_delete_forecasts_by_beach_mock_mode(self):
        """Test delete_forecasts_by_beach in mock mode"""
        client = SupabaseClient(use_mock=True)
        
        deleted_count = await client.delete_forecasts_by_beach(1)
        
        # Mock mode should return 0
        assert deleted_count == 0
    
    async def test_get_forecasts_by_beach_today_mock_mode(self):
        """Test get_forecasts_by_beach_today in mock mode"""
        mock_provider = Mock()
        mock_provider.get_forecasts_by_beach_today = Mock(return_value=[{"id": 1}])
        
        client = SupabaseClient(use_mock=True, mock_provider=mock_provider)
        
        forecasts = await client.get_forecasts_by_beach_today(1)
        
        assert len(forecasts) == 1
        mock_provider.get_forecasts_by_beach_today.assert_called_with(1)
    
    async def test_get_forecasts_by_beach_today_mock_mode_no_provider(self):
        """Test get_forecasts_by_beach_today in mock mode without provider"""
        client = SupabaseClient(use_mock=True)
        
        forecasts = await client.get_forecasts_by_beach_today(1)
        
        # Should return empty list
        assert forecasts == []


@pytest.mark.asyncio
class TestGetBeachByNameFlexibleSearch:
    """Tests for flexible search in get_beach_by_name() method"""
    
    async def test_get_beach_by_name_exact_match_priority(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_beach_data
    ):
        """Test that exact match is tried first and preferred"""
        # First call (exact match) returns data
        mock_response_exact = Mock()
        mock_response_exact.data = [sample_beach_data]
        
        # Setup: exact match should succeed
        mock_supabase_client.execute.return_value = mock_response_exact
        
        result = await supabase_client_with_mock.get_beach_by_name("Praia da Luz")
        
        assert result is not None
        assert result["name"] == "Praia da Luz"
        # Should have called eq() for exact match
        mock_supabase_client.eq.assert_called_with("name", "Praia da Luz")
        # Should NOT have called ilike() since exact match succeeded
        assert mock_supabase_client.ilike.call_count == 0
    
    async def test_get_beach_by_name_partial_match_fallback(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_beach_data
    ):
        """Test that partial match is tried when exact match fails"""
        # First call (exact match) returns empty
        mock_response_exact = Mock()
        mock_response_exact.data = []
        
        # Second call (partial match) returns data
        mock_response_partial = Mock()
        mock_response_partial.data = [sample_beach_data]
        
        # Setup: first call fails, second succeeds
        mock_supabase_client.execute.side_effect = [
            mock_response_exact,
            mock_response_partial
        ]
        
        result = await supabase_client_with_mock.get_beach_by_name("Luz")
        
        assert result is not None
        assert result["name"] == "Praia da Luz"
        # Should have called both eq() and ilike()
        mock_supabase_client.eq.assert_called_with("name", "Luz")
        mock_supabase_client.ilike.assert_called_with("name", "%Luz%")
    
    async def test_get_beach_by_name_case_insensitive(
        self,
        supabase_client_with_mock,
        mock_supabase_client,
        sample_beach_data
    ):
        """Test case-insensitive partial search"""
        # Exact match fails
        mock_response_exact = Mock()
        mock_response_exact.data = []
        
        # Partial match succeeds (ILIKE is case-insensitive)
        mock_response_partial = Mock()
        mock_response_partial.data = [sample_beach_data]
        
        mock_supabase_client.execute.side_effect = [
            mock_response_exact,
            mock_response_partial
        ]
        
        result = await supabase_client_with_mock.get_beach_by_name("carcavelos")
        
        assert result is not None
        # ILIKE should have been called with lowercase search term
        mock_supabase_client.ilike.assert_called_with("name", "%carcavelos%")
    
    async def test_get_beach_by_name_partial_not_found(
        self,
        supabase_client_with_mock,
        mock_supabase_client
    ):
        """Test that None is returned when both exact and partial match fail"""
        # Both calls return empty
        mock_response = Mock()
        mock_response.data = []
        mock_supabase_client.execute.return_value = mock_response
        
        result = await supabase_client_with_mock.get_beach_by_name("NonexistentBeach")
        
        assert result is None
        # Should have tried both strategies
        assert mock_supabase_client.execute.call_count == 2
