import pytest
from datetime import datetime, timezone, timedelta
import httpx

from app.services.forecastService import ForecastService
from app.schemas.forecastSchema import ForecastPoint, ForecastResponse
from tests.conftest import SAMPLE_STORMGLASS_RAW, MockResponse


# ============================================================================
# MAIN WORKFLOW TESTS
# ============================================================================

def test_generate_complete_workflow(monkeypatch, forecast_service):
    """Test the main generate() method that orchestrates the entire workflow"""
    
    def mock_get(self, url, params=None, headers=None, timeout=None):
        return MockResponse(SAMPLE_STORMGLASS_RAW)

    monkeypatch.setattr(httpx.Client, "get", mock_get)
    
    # Call the main generate method
    response = forecast_service.generate(include_debug=False)
    
    # Verify it returns a ForecastResponse
    assert isinstance(response, ForecastResponse)
    assert response.metadata is not None
    assert response.points is not None
    assert len(response.points) > 0
    
    # Verify raw data is present (categorization is now AI layer responsibility)
    assert response.points[0].waveHeight is not None
    assert response.points[0].time is not None


def test_generate_with_debug_info(monkeypatch, forecast_service):
    """Test generate() method with debug info enabled"""
    
    def mock_get(self, url, params=None, headers=None, timeout=None):
        return MockResponse(SAMPLE_STORMGLASS_RAW)

    monkeypatch.setattr(httpx.Client, "get", mock_get)
    
    response = forecast_service.generate(include_debug=True)
    
    assert response.debug is not None
    assert "raw_points_count" in response.debug
    assert "normalized_points" in response.debug
    assert response.points is not None
    assert len(response.points) > 0


# ============================================================================
# FETCH AND NORMALIZE TESTS
# ============================================================================

def test_normalize_raw_data(forecast_service):
    """Test normalizing Stormglass raw data into ForecastPoint objects"""
    
    points = forecast_service.normalize(SAMPLE_STORMGLASS_RAW)
    
    assert isinstance(points, list)
    assert len(points) > 0
    
    # Verify first point has correct values from preferred source (NOAA)
    first_point = points[0]
    assert isinstance(first_point, ForecastPoint)
    assert first_point.time is not None
    assert first_point.waveHeight == pytest.approx(0.94)  # NOAA value
    assert first_point.wavePeriod == pytest.approx(9.02)  # NOAA value
    assert first_point.windSpeed == pytest.approx(5.53)  # NOAA value
    assert first_point.waveDirection == pytest.approx(344.87)  # NOAA value
    assert first_point.windDirection == pytest.approx(153.57)  # NOAA value


def test_normalize_handles_empty_data(forecast_service):
    """Test normalize with empty hours array"""
    
    raw_data = {"hours": []}
    points = forecast_service.normalize(raw_data)
    
    assert isinstance(points, list)
    assert len(points) == 0



# ============================================================================
# HELPER FUNCTION TESTS
# ============================================================================

def test_pick_source_value_numeric():
    """Test picking source value with numeric input"""
    assert ForecastService._pick_source_value(1.23) == pytest.approx(1.23)
    assert ForecastService._pick_source_value(42) == pytest.approx(42.0)


def test_pick_source_value_dict_preferred():
    """Test picking source value with preferred sources"""
    val = {"noaa": 2.0, "sg": 3.0}
    assert ForecastService._pick_source_value(val) == pytest.approx(2.0)
    
    val2 = {"meteo": 5.5, "sg": 3.0}
    assert ForecastService._pick_source_value(val2) == pytest.approx(5.5)


def test_pick_source_value_dict_fallback(forecast_service):
    """Test picking source value with fallback"""
    val = {"a": None, "b": 4.5}
    assert ForecastService._pick_source_value(val) == pytest.approx(4.5)


def test_pick_source_value_none():
    """Test picking source value with None input"""
    assert ForecastService._pick_source_value(None) is None
    assert ForecastService._pick_source_value({"a": None, "b": None}) is None
