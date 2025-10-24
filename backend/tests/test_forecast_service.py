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


def test_score_point_good_conditions(forecast_service):
    """Test scoring with good surf conditions"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=2.5,
        swellPeriod=14.0,
        swellDirection=200.0,
        windSpeed=1.0,
    )
    scored = forecast_service.score_point(p, beach_facing_azimuth=20.0)
    assert scored.score is not None
    assert 0 <= scored.score <= 100
    assert scored.score_breakdown is not None


def test_score_point_bad_conditions(forecast_service):
    """Test scoring with poor surf conditions"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=0.1,
        swellPeriod=4.0,
        swellDirection=0.0,
        windSpeed=12.0,
    )
    s = forecast_service.score_point(p, beach_facing_azimuth=0.0)
    assert s.score is not None
    assert s.score <= 40


def test_score_point_no_azimuth(forecast_service):
    """Test scoring when beach azimuth is unknown"""
    p = ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=1.5,
        swellPeriod=10.0,
        windSpeed=5.0,
    )
    s = forecast_service.score_point(p, beach_facing_azimuth=None)
    assert s.score is not None
    assert 0 <= s.score <= 100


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


def test_compute_best_windows_multiple(forecast_service):
    """Test finding multiple best windows"""
    now = datetime.now(timezone.utc)
    pts = []
    for i, score in enumerate([70, 65, 30, 80, 75, 78]):
        p = ForecastPoint(time=now + timedelta(hours=i))
        p.score = score
        pts.append(p)

    windows = forecast_service.compute_best_windows(pts, min_score=60, min_hours=2)
    assert len(windows) == 2
    assert windows[0]["hours"] == 2
    assert windows[1]["hours"] == 3


def test_compute_best_windows_single(forecast_service):
    """Test finding single best window"""
    now = datetime.now(timezone.utc)
    pts = []
    for i, score in enumerate([70, 65, 30, 80, 75, 78]):
        p = ForecastPoint(time=now + timedelta(hours=i))
        p.score = score
        pts.append(p)

    windows = forecast_service.compute_best_windows(pts, min_score=80, min_hours=1)
    assert len(windows) >= 1
    assert any(w["avg_score"] >= 80 for w in windows)


def test_compute_best_windows_none():
    """Test when no windows meet criteria"""
    svc = ForecastService()
    now = datetime.now(timezone.utc)
    pts = []
    for i, score in enumerate([30, 25, 20, 15]):
        p = ForecastPoint(time=now + timedelta(hours=i))
        p.score = score
        pts.append(p)

    windows = svc.compute_best_windows(pts, min_score=60, min_hours=2)
    assert len(windows) == 0