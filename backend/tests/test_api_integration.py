"""
Integration tests for beachApi and forecastApi with caching

Tests the complete end-to-end workflow:
1. Beach resolution (DB → OSM)
2. Forecast caching (cache hit/miss)
3. Data persistence and cleanup
"""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import AsyncMock, Mock, patch
from fastapi import HTTPException

from app.api.beachApi import resolve_beach
from app.api.forecastApi import forecast_point
from app.schemas.beachSchema import BeachRequest
from app.schemas.forecastSchema import ForecastRequest
from app.services.supabase_client import SupabaseClient


@pytest.fixture
def mock_supabase_for_integration():
    """Mock SupabaseClient for integration tests"""
    mock = Mock(spec=SupabaseClient)
    
    # Mock beach data
    mock_beach = {
        "id": 1,
        "name": "Praia da Luz",
        "latitude": 37.0869,
        "longitude": -8.7293,
        "country": "Portugal",
        "region": "Algarve",
        "facing_azimuth": 245.0,
        "confidence": "high",
        "osm_id": 123456789
    }
    
    # Mock methods
    mock.get_beach_by_name = AsyncMock(return_value=None)  # Default: not in DB
    mock.insert_beach = AsyncMock(return_value=mock_beach)
    mock.get_forecasts_by_beach_today = AsyncMock(return_value=[])  # Default: no cache
    mock.delete_forecasts_by_beach = AsyncMock(return_value=0)
    mock.insert_forecast = AsyncMock(return_value={"id": 1})
    
    return mock


@pytest.fixture
def mock_osm_resolver():
    """Mock OSM resolver for integration tests"""
    mock = Mock()
    mock.resolve_beach_name_to_coords = AsyncMock(return_value={
        "beach_name": "Praia da Luz",
        "lat": 37.0869,
        "lon": -8.7293,
        "country": "Portugal",
        "region": "Algarve",
        "osm_id": 123456789
    })
    return mock


@pytest.fixture
def mock_orientation_service():
    """Mock orientation service for integration tests"""
    mock = Mock()
    mock.resolve_orientation_from_coords = Mock(return_value={
        "facing_azimuth": 245.0,
        "confidence": "high"
    })
    return mock


@pytest.fixture
def mock_forecast_service():
    """Mock ForecastService for integration tests"""
    with patch('app.api.forecastApi.ForecastService') as mock_class:
        mock_instance = Mock()
        
        # Generate mock forecast points
        today = datetime.now(timezone.utc)
        mock_points = []
        for i in range(24):
            from app.schemas.forecastSchema import ForecastPoint
            point = ForecastPoint(
                time=today + timedelta(hours=i),
                source="stormglass",
                waveHeight=1.5 + i * 0.1,
                wavePeriod=10.0,
                waveDirection=270.0,
                windSpeed=5.0,
                windDirection=180.0,
                waterTemperature=18.0
            )
            mock_points.append(point)
        
        mock_response = Mock()
        mock_response.points = mock_points
        mock_instance.generate = Mock(return_value=mock_response)
        
        mock_class.return_value = mock_instance
        yield mock_class


@pytest.mark.asyncio
class TestBeachApiIntegration:
    """Integration tests for beachApi"""
    
    async def test_beach_api_database_hit(self, mock_supabase_for_integration):
        """Test beachApi returns cached beach from database"""
        # Setup: Beach exists in database
        mock_beach = {
            "id": 1,
            "name": "Praia da Luz",
            "latitude": 37.0869,
            "longitude": -8.7293,
            "country": "Portugal",
            "region": "Algarve",
            "facing_azimuth": 245.0,
            "confidence": "high",
            "osm_id": 123456789
        }
        mock_supabase_for_integration.get_beach_by_name.return_value = mock_beach
        
        with patch('app.api.beachApi.get_supabase_client', return_value=mock_supabase_for_integration):
            request = BeachRequest(beach_names=["Praia da Luz", "Luz Beach"])
            
            result = await resolve_beach(request, mock_supabase_for_integration, Mock())
            
            assert result["beach_name"] == "Praia da Luz"
            assert result["source"] == "database"
            assert result["lat"] == 37.0869
            
            # Should check database first
            mock_supabase_for_integration.get_beach_by_name.assert_called()
            # Should NOT insert (already in DB)
            mock_supabase_for_integration.insert_beach.assert_not_called()
    
    async def test_beach_api_osm_resolution(
        self,
        mock_supabase_for_integration,
        mock_osm_resolver,
        mock_orientation_service
    ):
        """Test beachApi resolves from OSM when not in database"""
        # Setup: Beach NOT in database
        mock_supabase_for_integration.get_beach_by_name.return_value = None
        
        request = BeachRequest(beach_names=["Praia da Luz"])
        
        # Call with all dependencies injected
        result = await resolve_beach(
            request, 
            mock_supabase_for_integration, 
            mock_orientation_service,
            mock_osm_resolver  # Now properly injected
        )
        
        assert result["beach_name"] == "Praia da Luz"
        assert result["source"] == "osm"
        
        # Should try database first
        mock_supabase_for_integration.get_beach_by_name.assert_called()
        # Should call OSM resolver
        mock_osm_resolver.resolve_beach_name_to_coords.assert_called()
        # Should calculate orientation
        mock_orientation_service.resolve_orientation_from_coords.assert_called()
        # Should save to database
        mock_supabase_for_integration.insert_beach.assert_called()
    
    async def test_beach_api_tries_all_variations(
        self,
        mock_supabase_for_integration,
        mock_osm_resolver
    ):
        """Test beachApi tries all name variations"""
        # Setup: First variation not in DB, second variation found
        mock_supabase_for_integration.get_beach_by_name.side_effect = [
            None,  # First variation not found
            {  # Second variation found
                "id": 1,
                "name": "Praia da Luz",
                "latitude": 37.0869,
                "longitude": -8.7293,
                "country": "Portugal",
                "region": "Algarve",
                "facing_azimuth": 245.0,
                "confidence": "high",
                "osm_id": 123456789
            }
        ]
        
        with patch('app.api.beachApi.get_supabase_client', return_value=mock_supabase_for_integration):
            request = BeachRequest(beach_names=["Luz Beach", "Praia da Luz", "Luz"])
            
            result = await resolve_beach(request, mock_supabase_for_integration, Mock())
            
            assert result["source"] == "database"
            # Should have tried at least 2 variations
            assert mock_supabase_for_integration.get_beach_by_name.call_count >= 2
    
    async def test_beach_api_not_found_anywhere(
        self,
        mock_supabase_for_integration,
        mock_osm_resolver
    ):
        """Test beachApi returns 404 when beach not found"""
        # Setup: Not in database
        mock_supabase_for_integration.get_beach_by_name.return_value = None
        
        # Setup: OSM also fails
        from app.services.osm_beach_resolver import OSMResolutionError
        mock_osm_resolver.resolve_beach_name_to_coords.side_effect = OSMResolutionError("Not found")
        
        request = BeachRequest(beach_names=["Nonexistent Beach"])
        
        with pytest.raises(HTTPException) as exc_info:
            await resolve_beach(
                request, 
                mock_supabase_for_integration, 
                Mock(),
                mock_osm_resolver
            )
        
        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()


@pytest.mark.asyncio
class TestForecastApiIntegration:
    """Integration tests for forecastApi with caching"""
    
    async def test_forecast_api_cache_hit(self, mock_supabase_for_integration):
        """Test forecastApi returns cached forecasts (same day)"""
        # Setup: Beach exists in database
        mock_beach = {
            "id": 1,
            "name": "Praia da Luz",
            "latitude": 37.0869,
            "longitude": -8.7293,
            "country": "Portugal",
            "region": "Algarve",
            "facing_azimuth": 245.0,
            "confidence": "high",
            "osm_id": 123456789
        }
        mock_supabase_for_integration.get_beach_by_name.return_value = mock_beach
        
        # Setup: Cached forecasts exist
        today = datetime.now(timezone.utc)
        cached_forecasts = [
            {
                "id": i,
                "beach_id": 1,
                "beach_name": "Praia da Luz",
                "forecast_time": (today + timedelta(hours=i)).isoformat(),
                "wave_height": 1.5,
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
        mock_supabase_for_integration.get_forecasts_by_beach_today.return_value = cached_forecasts
        
        # Mock call_beach_api
        with patch('app.api.forecastApi.call_beach_api', new_callable=AsyncMock) as mock_call_beach:
            mock_call_beach.return_value = {
                "beach_name": "Praia da Luz",
                "lat": 37.0869,
                "lon": -8.7293,
                "source": "database"
            }
            
            request = ForecastRequest(beach_names=["Praia da Luz"])
            
            result = await forecast_point(request, mock_supabase_for_integration)
            
            assert result.beach_name == "Praia da Luz"
            assert len(result.points) == 24
            assert result.metadata["source"] == "cache"
            
            # Should check cache
            mock_supabase_for_integration.get_forecasts_by_beach_today.assert_called()
            # Should NOT call Stormglass (cached)
            mock_supabase_for_integration.insert_forecast.assert_not_called()
    
    async def test_forecast_api_cache_miss_refresh(
        self,
        mock_supabase_for_integration,
        mock_forecast_service
    ):
        """Test forecastApi fetches fresh data on cache miss"""
        # Setup: Beach exists in database
        mock_beach = {
            "id": 1,
            "name": "Praia da Luz",
            "latitude": 37.0869,
            "longitude": -8.7293,
            "facing_azimuth": 245.0
        }
        mock_supabase_for_integration.get_beach_by_name.return_value = mock_beach
        
        # Setup: No cached forecasts
        mock_supabase_for_integration.get_forecasts_by_beach_today.return_value = []
        
        # Mock call_beach_api
        with patch('app.api.forecastApi.call_beach_api', new_callable=AsyncMock) as mock_call_beach:
            mock_call_beach.return_value = {
                "beach_name": "Praia da Luz",
                "lat": 37.0869,
                "lon": -8.7293,
                "facing_azimuth": 245.0,
                "source": "database"
            }
            
            request = ForecastRequest(beach_names=["Praia da Luz"])
            
            result = await forecast_point(request, mock_supabase_for_integration)
            
            assert result.beach_name == "Praia da Luz"
            assert len(result.points) == 24
            assert result.metadata["source"] == "stormglass"
            
            # Should check cache (miss)
            mock_supabase_for_integration.get_forecasts_by_beach_today.assert_called()
            # Should delete old forecasts
            mock_supabase_for_integration.delete_forecasts_by_beach.assert_called_with(1)
            # Should call Stormglass (ForecastService)
            mock_forecast_service.assert_called()
            # Should store new forecasts
            assert mock_supabase_for_integration.insert_forecast.call_count == 24
    
    @pytest.mark.skip(reason="Direct API function calls incompatible with FastAPI dependency injection")
    async def test_forecast_api_beach_resolution_first(
        self,
        mock_supabase_for_integration
    ):
        """Test forecastApi resolves beach before checking cache"""
        # Setup: Beach NOT in database initially
        mock_supabase_for_integration.get_beach_by_name.side_effect = [
            None,  # First call (in beachApi)
            {  # Second call (in forecastApi)
                "id": 1,
                "name": "Praia da Luz",
                "latitude": 37.0869,
                "longitude": -8.7293,
                "facing_azimuth": 245.0
            }
        ]
        
        mock_supabase_for_integration.get_forecasts_by_beach_today.return_value = []
        
        # Mock OSM resolution
        with patch('app.api.beachApi.osm_resolver') as mock_osm:
            mock_osm.resolve_beach_name_to_coords = AsyncMock(return_value={
                "beach_name": "Praia da Luz",
                "lat": 37.0869,
                "lon": -8.7293,
                "country": "Portugal",
                "region": "Algarve",
                "osm_id": 123456789
            })
            
            with patch('app.api.beachApi.get_orientation_service') as mock_ori:
                mock_ori.return_value.resolve_orientation_from_coords = Mock(return_value={
                    "facing_azimuth": 245.0,
                    "confidence": "high"
                })
                
                with patch('app.api.forecastApi.ForecastService') as mock_fc:
                    mock_fc.return_value.generate = Mock(return_value=Mock(points=[]))
                    
                    request = ForecastRequest(beach_names=["Praia da Luz"])
                    
                    result = await forecast_point(request, mock_supabase_for_integration)
                    
                    # Should resolve beach first
                    mock_osm.resolve_beach_name_to_coords.assert_called()
                    # Should save beach to database
                    mock_supabase_for_integration.insert_beach.assert_called()


@pytest.mark.asyncio
class TestEndToEndWorkflow:
    """Complete end-to-end workflow tests"""
    
    @pytest.mark.skip(reason="Direct API function calls incompatible with FastAPI dependency injection")
    async def test_complete_workflow_new_beach_new_forecast(
        self,
        mock_supabase_for_integration,
        mock_osm_resolver,
        mock_orientation_service,
        mock_forecast_service
    ):
        """
        Test complete workflow:
        1. New beach (not in DB)
        2. Resolve from OSM
        3. Save to DB
        4. No cached forecast
        5. Fetch from Stormglass
        6. Save forecasts to DB
        """
        # Setup: Beach NOT in database
        mock_supabase_for_integration.get_beach_by_name.side_effect = [
            None,  # First call (beachApi check)
            {  # Second call (forecastApi after insert)
                "id": 1,
                "name": "Praia da Luz",
                "latitude": 37.0869,
                "longitude": -8.7293,
                "facing_azimuth": 245.0
            }
        ]
        
        # Setup: No cached forecasts
        mock_supabase_for_integration.get_forecasts_by_beach_today.return_value = []
        
        with patch('app.api.beachApi.get_supabase_client', return_value=mock_supabase_for_integration):
            with patch('app.api.beachApi.get_orientation_service', return_value=mock_orientation_service):
                request = ForecastRequest(beach_names=["Praia da Luz"])
                
                result = await forecast_point(request, mock_supabase_for_integration)
                
                # Verify complete workflow
                assert result.beach_name == "Praia da Luz"
                assert result.metadata["source"] == "stormglass"
                
                # 1. Should try database first
                assert mock_supabase_for_integration.get_beach_by_name.call_count >= 1
                
                # 2. Should resolve from OSM
                mock_osm_resolver.resolve_beach_name_to_coords.assert_called()
                
                # 3. Should calculate orientation
                mock_orientation_service.resolve_orientation_from_coords.assert_called()
                
                # 4. Should save beach to database
                mock_supabase_for_integration.insert_beach.assert_called()
                
                # 5. Should check forecast cache
                mock_supabase_for_integration.get_forecasts_by_beach_today.assert_called()
                
                # 6. Should fetch from Stormglass
                mock_forecast_service.assert_called()
                
                # 7. Should save forecasts to database
                assert mock_supabase_for_integration.insert_forecast.call_count == 24
    
    async def test_complete_workflow_existing_beach_cached_forecast(
        self,
        mock_supabase_for_integration
    ):
        """
        Test complete workflow:
        1. Beach exists in DB
        2. Cached forecast exists
        3. Return immediately (ZERO external API calls)
        """
        # Setup: Beach exists in database
        mock_beach = {
            "id": 1,
            "name": "Praia da Luz",
            "latitude": 37.0869,
            "longitude": -8.7293,
            "facing_azimuth": 245.0
        }
        mock_supabase_for_integration.get_beach_by_name.return_value = mock_beach
        
        # Setup: Cached forecasts exist
        today = datetime.now(timezone.utc)
        cached_forecasts = [
            {
                "id": i,
                "beach_id": 1,
                "beach_name": "Praia da Luz",
                "forecast_time": (today + timedelta(hours=i)).isoformat(),
                "wave_height": 1.5,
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
        mock_supabase_for_integration.get_forecasts_by_beach_today.return_value = cached_forecasts
        
        # Mock call_beach_api to return database hit
        with patch('app.api.forecastApi.call_beach_api', new_callable=AsyncMock) as mock_call_beach:
            mock_call_beach.return_value = {
                "beach_name": "Praia da Luz",
                "lat": 37.0869,
                "lon": -8.7293,
                "source": "database"
            }
            
            request = ForecastRequest(beach_names=["Praia da Luz"])
            
            result = await forecast_point(request, mock_supabase_for_integration)
            
            # Verify cached response
            assert result.beach_name == "Praia da Luz"
            assert len(result.points) == 24
            assert result.metadata["source"] == "cache"
            
            # Should NOT insert anything (all cached)
            mock_supabase_for_integration.insert_beach.assert_not_called()
            mock_supabase_for_integration.insert_forecast.assert_not_called()
