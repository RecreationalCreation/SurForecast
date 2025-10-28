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
    
    # Verify categorization was applied
    assert response.points[0].waveHeightCategory is not None
    assert response.points[0].wavePeriodCategory is not None
    assert response.points[0].windSpeedCategory is not None
    assert response.points[0].angles is not None


def test_generate_with_debug_info(monkeypatch, forecast_service):
    """Test generate() method with debug info enabled"""
    
    def mock_get(self, url, params=None, headers=None, timeout=None):
        return MockResponse(SAMPLE_STORMGLASS_RAW)

    monkeypatch.setattr(httpx.Client, "get", mock_get)
    
    response = forecast_service.generate(include_debug=True)
    
    assert response.debug is not None
    assert "raw_points_count" in response.debug
    assert "normalized_points" in response.debug
    assert "categorized_points" in response.debug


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
# CATEGORIZATION TESTS
# ============================================================================

def test_categorize_wave_height(forecast_service):
    """Test wave height categorization"""
    assert forecast_service.categorize_wave_height(None) is None
    assert forecast_service.categorize_wave_height(0.3) == "very small"
    assert forecast_service.categorize_wave_height(0.8) == "small" 
    assert forecast_service.categorize_wave_height(1.5) == "medium"
    assert forecast_service.categorize_wave_height(3.0) == "large"
    assert forecast_service.categorize_wave_height(4.5) == "very large"


def test_categorize_wave_period(forecast_service):
    """Test wave period categorization"""
    assert forecast_service.categorize_wave_period(None) is None
    assert forecast_service.categorize_wave_period(6.0) == "short"
    assert forecast_service.categorize_wave_period(10.0) == "medium"
    assert forecast_service.categorize_wave_period(15.0) == "long"


def test_categorize_wind_speed(forecast_service):
    """Test wind speed categorization"""
    assert forecast_service.categorize_wind_speed(None) is None
    assert forecast_service.categorize_wind_speed(2.0) == "weak"
    assert forecast_service.categorize_wind_speed(5.0) == "moderate"
    assert forecast_service.categorize_wind_speed(10.0) == "strong"


# ============================================================================
# ANGULAR CALCULATIONS TESTS
# ============================================================================

def test_calculate_angles_with_beach_azimuth(forecast_service):
    """Test angular calculations between wave/wind and beach orientation"""
    beach_azimuth = 180.0
    angles = forecast_service.calculate_angles(165.0, 90.0, beach_azimuth)
    
    assert angles is not None
    assert "wave_to_beach" in angles
    assert angles["wave_to_beach"] == pytest.approx(15.0)
    assert angles["wave_alignment"] == "frontal"
    assert angles["wind_to_beach"] == pytest.approx(90.0)
    assert angles["wind_alignment"] == "side-onshore"


def test_calculate_angles_no_beach_azimuth(forecast_service):
    """Test that angles are None when beach azimuth is not provided"""
    angles = forecast_service.calculate_angles(180.0, 90.0, None)
    assert angles is None


def test_calculate_angles_wave_alignments(forecast_service):
    """Test wave alignment classification"""
    beach_azimuth = 180.0
    
    angles = forecast_service.calculate_angles(165.0, None, beach_azimuth)
    assert angles["wave_alignment"] == "frontal"
    
    angles = forecast_service.calculate_angles(135.0, None, beach_azimuth)
    assert angles["wave_alignment"] == "diagonal"
    
    angles = forecast_service.calculate_angles(90.0, None, beach_azimuth)
    assert angles["wave_alignment"] == "lateral"
    
    angles = forecast_service.calculate_angles(30.0, None, beach_azimuth)
    assert angles["wave_alignment"] == "offshore"


def test_calculate_angles_wind_alignments(forecast_service):
    """Test wind alignment classification"""
    beach_azimuth = 180.0
    
    angles = forecast_service.calculate_angles(None, 150.0, beach_azimuth)
    assert angles["wind_alignment"] == "onshore"
    
    angles = forecast_service.calculate_angles(None, 110.0, beach_azimuth)
    assert angles["wind_alignment"] == "side-onshore"
    
    angles = forecast_service.calculate_angles(None, 70.0, beach_azimuth)
    assert angles["wind_alignment"] == "side-offshore"
    
    angles = forecast_service.calculate_angles(None, 0.0, beach_azimuth)
    assert angles["wind_alignment"] == "offshore"


# ============================================================================
# CONDITION CATEGORIZATION TESTS
# ============================================================================

def test_categorize_conditions_complete(forecast_service):
    """Test full condition categorization with all data present"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        waveHeight=2.0,
        wavePeriod=12.0,
        waveDirection=200.0,
        windSpeed=4.0,
        windDirection=120.0,
    )
    beach_azimuth = 225.0
    
    categorized = forecast_service.categorize_conditions(p, beach_azimuth)
    
    assert categorized.waveHeightCategory == "medium"
    assert categorized.wavePeriodCategory == "medium"
    assert categorized.windSpeedCategory == "moderate"
    assert categorized.angles is not None
    assert "wave_to_beach" in categorized.angles
    assert "wind_to_beach" in categorized.angles


def test_categorize_conditions_partial_data(forecast_service):
    """Test condition categorization with partial data"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        waveHeight=1.0,
        wavePeriod=None,
        waveDirection=None,
        windSpeed=6.0,
        windDirection=90.0,
    )
    
    categorized = forecast_service.categorize_conditions(p, 180.0)
    
    assert categorized.waveHeightCategory == "small"
    assert categorized.wavePeriodCategory is None
    assert categorized.windSpeedCategory == "moderate"
    assert categorized.angles is not None
    assert "wind_to_beach" in categorized.angles
    assert "wave_to_beach" not in categorized.angles


def test_categorize_conditions_no_beach_azimuth(forecast_service):
    """Test condition categorization without beach azimuth"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        waveHeight=1.5,
        wavePeriod=8.0,
        windSpeed=3.0,
    )
    
    categorized = forecast_service.categorize_conditions(p, None)
    
    assert categorized.waveHeightCategory == "medium"
    assert categorized.wavePeriodCategory == "short"
    assert categorized.windSpeedCategory == "weak"
    assert categorized.angles is None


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


def test_pick_source_value_dict_fallback():
    """Test picking source value with fallback"""
    val = {"a": None, "b": 4.5}
    assert ForecastService._pick_source_value(val) == pytest.approx(4.5)


def test_pick_source_value_none():
    """Test picking source value with None input"""
    assert ForecastService._pick_source_value(None) is None
    assert ForecastService._pick_source_value({"a": None, "b": None}) is None


def test_angle_diff_cardinal():
    """Test angle difference calculation"""
    assert ForecastService._angle_diff(0.0, 180.0) == pytest.approx(180.0)
    assert ForecastService._angle_diff(10.0, 350.0) == pytest.approx(20.0)
    assert ForecastService._angle_diff(0.0, 90.0) == pytest.approx(90.0)