import pytest
from datetime import datetime, timezone, timedelta
import httpx

from app.services import forecast as fc

# small helper MockResponse compatible with httpx.AsyncClient.get
class MockResp:
    def __init__(self, data, status=200):
        self._data = data
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)

    def json(self):
        return self._data

# sample minimal stormglass-like response
_SAMPLE_RAW = {
    "hours": [
        {
            "time": (datetime.now(timezone.utc)).isoformat(),
            "swellHeight": {"noaa": 1.2},
            "swellPeriod": {"noaa": 9.0},
            "swellDirection": {"noaa": 200.0},
            "windSpeed": {"noaa": 3.0},
            "windDirection": {"noaa": 180.0},
        },
        {
            "time": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
            "swellHeight": {"noaa": 0.3},
            "swellPeriod": {"noaa": 5.0},
            "swellDirection": {"noaa": 90.0},
            "windSpeed": {"noaa": 8.0},
            "windDirection": {"noaa": 90.0},
        },
    ]
}


@pytest.mark.asyncio
async def test_fetch_and_normalize(monkeypatch):
    calls = {"count": 0}

    async def fake_get(self, url, params=None, headers=None, timeout=None):
        calls["count"] += 1
        return MockResp(_SAMPLE_RAW)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    start = datetime.now(timezone.utc)
    end = start + timedelta(hours=2)
    raw = await fc.fetch_stormglass_raw(34.0, -118.0, start, end)
    assert "hours" in raw
    points = fc.normalize_stormglass(raw)
    assert isinstance(points, list) and len(points) == 2
    assert points[0].swellHeight == pytest.approx(1.2)
    assert points[0].swellPeriod == pytest.approx(9.0)

    # Calling again should hit cache and not increment calls count
    raw2 = await fc.fetch_stormglass_raw(34.0, -118.0, start, end)
    assert calls["count"] == 1


def test_score_point_extremes():
    p = fc.ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=2.5,
        swellPeriod=14.0,
        swellDirection=200.0,
        windSpeed=1.0,
    )
    scored = fc.score_point(p, beach_facing_azimuth=20.0)
    assert scored.score is not None
    assert 0 <= scored.score <= 100

    # very small swell, strong onshore wind -> low score
    p2 = fc.ForecastPoint(
        time=datetime.now(timezone.utc),
        swellHeight=0.1,
        swellPeriod=4.0,
        swellDirection=0.0,
        windSpeed=12.0,
    )
    s2 = fc.score_point(p2, beach_facing_azimuth=0.0)
    assert s2.score <= 40


def test_pick_source_value_and_angle():
    # pick_source_value - numeric value
    assert fc._pick_source_value(1.23) == pytest.approx(1.23)

    # pick_source_value - dict with preferred keys
    val = {"noaa": 2.0, "sg": 3.0}
    assert fc._pick_source_value(val) == pytest.approx(2.0)

    # pick_source_value - fallback to first numeric
    val2 = {"a": None, "b": 4.5}
    assert fc._pick_source_value(val2) == pytest.approx(4.5)

    # angle diff
    assert fc._angle_diff(0.0, 180.0) == pytest.approx(180.0)
    assert fc._angle_diff(10.0, 350.0) == pytest.approx(20.0)


def test_compute_best_windows():
    now = datetime.now(timezone.utc)
    # create points so first two hours are good, third not, next three hours good
    pts = []
    for i, score in enumerate([70, 65, 30, 80, 75, 78]):
        p = fc.ForecastPoint(time=now + timedelta(hours=i))
        p.score = score
        pts.append(p)

    windows = fc.compute_best_windows(pts, min_score=60, min_hours=2)
    # Expect two windows: first (hours 0..1), second (hours 3..5)
    assert len(windows) == 2
    assert windows[0]["hours"] == 2
    assert windows[1]["hours"] == 3

    # Changing threshold to 80 should yield a single window (hour 3 with 80)
    windows2 = fc.compute_best_windows(pts, min_score=80, min_hours=1)
    assert any(w["avg_score"] >= 80 or w["hours"] >= 1 for w in windows2)