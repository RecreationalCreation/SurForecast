import pytest
from datetime import datetime, timezone, timedelta
import httpx

from app.services.forecastService import ForecastService, ForecastPoint
from tests.conftest import (
    MockAsyncResponse,
    SAMPLE_STORMGLASS_RAW,
    _default_async_get_factory,
    make_async_get_empty,
    make_async_get_error,
)


@pytest.mark.asyncio
async def test_fetch_and_normalize(monkeypatch, forecast_service, patch_httpx_async_get):
    """Test fetching raw data from Stormglass and normalizing into ForecastPoint list"""
    calls = {"count": 0}

    async def counting_get(self, url, params=None, headers=None, timeout=None):
        calls["count"] += 1
        return MockAsyncResponse(SAMPLE_STORMGLASS_RAW)

    monkeypatch.setattr(httpx.AsyncClient, "get", counting_get)
    start = datetime.now(timezone.utc)
    end = start + timedelta(hours=2)
    
    raw = await forecast_service.fetch_raw(34.0, -118.0, start, end)
    assert "hours" in raw
    
    points = forecast_service.normalize(raw)
    assert isinstance(points, list) and len(points) == 2
    assert points[0].swellHeight == pytest.approx(1.2)
    assert points[0].swellPeriod == pytest.approx(9.0)

    # Calling again should hit cache and not increment calls count
    raw2 = await forecast_service.fetch_raw(34.0, -118.0, start, end)
    assert calls["count"] == 1


@pytest.mark.asyncio
async def test_fetch_with_error(monkeypatch, forecast_service):
    """Test handling of HTTP errors"""
    monkeypatch.setattr(httpx.AsyncClient, "get", make_async_get_error())
    start = datetime.now(timezone.utc)
    end = start + timedelta(hours=2)
    
    with pytest.raises(httpx.HTTPStatusError):
        await forecast_service.fetch_raw(34.0, -118.0, start, end)


@pytest.mark.asyncio
async def test_fetch_empty_data(monkeypatch, forecast_service):
    """Test handling of empty forecast data"""
    monkeypatch.setattr(httpx.AsyncClient, "get", make_async_get_empty())
    start = datetime.now(timezone.utc)
    end = start + timedelta(hours=2)
    
    raw = await forecast_service.fetch_raw(34.0, -118.0, start, end)
    points = forecast_service.normalize(raw)
    assert isinstance(points, list) and len(points) == 0


def test_categorize_swell_height(forecast_service):
    """Test swell height categorization into objective ranges"""
    assert forecast_service.categorize_swell_height(None) is None
    assert forecast_service.categorize_swell_height(0.3) == "very small"
    assert forecast_service.categorize_swell_height(0.8) == "small" 
    assert forecast_service.categorize_swell_height(1.5) == "medium"
    assert forecast_service.categorize_swell_height(3.0) == "large"
    assert forecast_service.categorize_swell_height(4.5) == "very large"


def test_categorize_swell_period(forecast_service):
    """Test swell period categorization into objective ranges"""
    assert forecast_service.categorize_swell_period(None) is None
    assert forecast_service.categorize_swell_period(6.0) == "short"
    assert forecast_service.categorize_swell_period(10.0) == "medium"
    assert forecast_service.categorize_swell_period(15.0) == "long"


def test_categorize_wind_speed(forecast_service):
    """Test wind speed categorization into objective ranges"""
    assert forecast_service.categorize_wind_speed(None) is None
    assert forecast_service.categorize_wind_speed(2.0) == "weak"
    assert forecast_service.categorize_wind_speed(5.0) == "moderate"
    assert forecast_service.categorize_wind_speed(10.0) == "strong"


def test_calculate_angles_with_beach_azimuth(forecast_service):
    """Test angular calculations between swell/wind and beach orientation"""
    # Beach facing 180° (south)
    beach_azimuth = 180.0
    
    # Test swell from 165° (slightly from SE) - should be frontal
    angles = forecast_service.calculate_angles(165.0, 90.0, beach_azimuth)
    
    assert angles is not None
    assert "swell_to_beach" in angles
    assert angles["swell_to_beach"] == 15.0
    assert angles["swell_alignment"] == "frontal"
    assert angles["wind_to_beach"] == 90.0
    assert angles["wind_alignment"] == "side-offshore"


def test_calculate_angles_no_beach_azimuth(forecast_service):
    """Test angular calculations when beach azimuth is unknown"""
    angles = forecast_service.calculate_angles(180.0, 90.0, None)
    assert angles is None


def test_calculate_angles_swell_alignments(forecast_service):
    """Test different swell alignment classifications"""
    beach_azimuth = 180.0
    
    # Frontal (15° difference)
    angles = forecast_service.calculate_angles(165.0, None, beach_azimuth)
    assert angles["swell_alignment"] == "frontal"
    
    # Diagonal (45° difference)  
    angles = forecast_service.calculate_angles(135.0, None, beach_azimuth)
    assert angles["swell_alignment"] == "diagonal"
    
    # Lateral (90° difference)
    angles = forecast_service.calculate_angles(90.0, None, beach_azimuth)
    assert angles["swell_alignment"] == "lateral"
    
    # Offshore (150° difference)
    angles = forecast_service.calculate_angles(30.0, None, beach_azimuth)
    assert angles["swell_alignment"] == "offshore"


def test_calculate_angles_wind_alignments(forecast_service):
    """Test different wind alignment classifications"""
    beach_azimuth = 180.0
    
    # Onshore (30° difference)
    angles = forecast_service.calculate_angles(None, 150.0, beach_azimuth)
    assert angles["wind_alignment"] == "onshore"
    
    # Side-onshore (70° difference)
    angles = forecast_service.calculate_angles(None, 110.0, beach_azimuth)
    assert angles["wind_alignment"] == "side-onshore"
    
    # Side-offshore (110° difference)
    angles = forecast_service.calculate_angles(None, 70.0, beach_azimuth)
    assert angles["wind_alignment"] == "side-offshore"
    
    # Offshore (180° difference)
    angles = forecast_service.calculate_angles(None, 0.0, beach_azimuth)
    assert angles["wind_alignment"] == "offshore"


def test_categorize_conditions_complete(forecast_service):
    """Test complete condition categorization with all parameters"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=2.0,
        swellPeriod=12.0,
        swellDirection=200.0,
        windSpeed=4.0,
        windDirection=120.0,
    )
    
    beach_azimuth = 225.0
    categorized = forecast_service.categorize_conditions(p, beach_azimuth)
    
    assert categorized.swellHeightCategory == "medium"
    assert categorized.swellPeriodCategory == "long"
    assert categorized.windSpeedCategory == "moderate"
    assert categorized.angles is not None
    assert "swell_to_beach" in categorized.angles
    assert "wind_to_beach" in categorized.angles


def test_categorize_conditions_partial_data(forecast_service):
    """Test categorization with missing data"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=1.0,
        swellPeriod=None,  # Missing period
        swellDirection=None,  # Missing direction
        windSpeed=6.0,
        windDirection=90.0,
    )
    
    categorized = forecast_service.categorize_conditions(p, 180.0)
    
    assert categorized.swellHeightCategory == "small"
    assert categorized.swellPeriodCategory is None
    assert categorized.windSpeedCategory == "moderate"
    # Should still have wind angles even without swell direction
    assert categorized.angles is not None
    assert "wind_to_beach" in categorized.angles
    assert "swell_to_beach" not in categorized.angles


def test_categorize_conditions_no_beach_azimuth(forecast_service):
    """Test categorization without beach azimuth"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=1.5,
        swellPeriod=8.0,
        windSpeed=3.0,
    )
    
    categorized = forecast_service.categorize_conditions(p, None)
    
    assert categorized.swellHeightCategory == "medium"
    assert categorized.swellPeriodCategory == "short"
    assert categorized.windSpeedCategory == "weak"
    assert categorized.angles is None


def test_pick_source_value_numeric():
    """Test extracting numeric value directly"""
    assert ForecastService._pick_source_value(1.23) == pytest.approx(1.23)
    assert ForecastService._pick_source_value(42) == pytest.approx(42.0)


def test_pick_source_value_dict_preferred():
    """Test extracting value from dict with preferred sources"""
    val = {"noaa": 2.0, "sg": 3.0}
    assert ForecastService._pick_source_value(val) == pytest.approx(2.0)
    
    val2 = {"meteo": 5.5, "sg": 3.0}
    assert ForecastService._pick_source_value(val2) == pytest.approx(5.5)


def test_pick_source_value_dict_fallback():
    """Test fallback to first numeric value in dict"""
    val = {"a": None, "b": 4.5}
    assert ForecastService._pick_source_value(val) == pytest.approx(4.5)


def test_pick_source_value_none():
    """Test handling of None values"""
    assert ForecastService._pick_source_value(None) is None
    assert ForecastService._pick_source_value({"a": None, "b": None}) is None


def test_angle_diff_cardinal():
    """Test angle difference for cardinal directions"""
    assert ForecastService._angle_diff(0.0, 180.0) == pytest.approx(180.0)
    assert ForecastService._angle_diff(10.0, 350.0) == pytest.approx(20.0)
    assert ForecastService._angle_diff(0.0, 90.0) == pytest.approx(90.0)


def test_angle_diff_symmetry():
    """Test angle difference is symmetric"""
    diff1 = ForecastService._angle_diff(45.0, 120.0)
    diff2 = ForecastService._angle_diff(120.0, 45.0)
    assert diff1 == pytest.approx(diff2)


def test_normalize_creates_forecast_points_without_categories(forecast_service):
    """Test that normalize creates ForecastPoint objects without pre-filled categories"""
    raw_data = {
        "hours": [
            {
                "time": datetime.now(timezone.utc).isoformat(),
                "swellHeight": {"noaa": 2.5},
                "swellPeriod": {"noaa": 11.0},
                "windSpeed": {"noaa": 6.0},
            }
        ]
    }
    
    points = forecast_service.normalize(raw_data)
    assert len(points) == 1
    
    point = points[0]
    assert point.swellHeight == pytest.approx(2.5)
    assert point.swellPeriod == pytest.approx(11.0)
    assert point.windSpeed == pytest.approx(6.0)
    
    # Categories should be None initially (filled by categorize_conditions)
    assert point.swellHeightCategory is None
    assert point.swellPeriodCategory is None
    assert point.windSpeedCategory is None
    assert point.angles is None