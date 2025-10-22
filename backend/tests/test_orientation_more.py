import httpx
from app.services import orientation as o
import pytest


class MockResponse:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        return None


def _coastline_geom():
    return {
        "elements": [
            {
                "type": "way",
                "geometry": [
                    {"lat": 33.999, "lon": -118.001},
                    {"lat": 34.001, "lon": -117.999},
                ],
            }
        ]
    }


def _empty_elems():
    return {"elements": []}


def make_post_both_water():
    """
    Return a post(...) function that:
      - returns coastline for coastline queries
      - returns non-empty elements for water queries (both sides water)
      - otherwise empty
    """

    def post(*args, **kwargs):
        data = kwargs.get("data") or (args[1] if len(args) > 1 else "")
        q = ""
        if isinstance(data, dict):
            q = data.get("data", "")
        elif isinstance(data, str):
            q = data

        if "natural=coastline" in q:
            return MockResponse(_coastline_geom())
        if "natural=water" in q or "way[water]" in q or "waterway" in q:
            return MockResponse({"elements": [{"type": "way", "id": 1}]})
        return MockResponse({"elements": []})

    return post


def make_post_no_coastline():
    """Always return empty elements (simulates no coastline found)"""

    def post(*args, **kwargs):
        return MockResponse(_empty_elems())

    return post


def make_post_raise():
    """Simulate httpx raising an exception (network or timeout)"""

    def post(*args, **kwargs):
        raise httpx.RequestError("simulated network error")

    return post


def test_both_sides_water_yields_medium_confidence(monkeypatch):
    """
    If both sampled sides are water, the implementation marks the result as ambiguous.
    If coastline is found at a small radius (100 m) and both sides are water,
    confidence should be 'medium' (per the heuristic).
    """
    monkeypatch.setattr(httpx, "post", make_post_both_water())
    res = o.resolve_beach_orientation(34.0, -118.0)
    assert isinstance(res, dict)
    assert res["facing_azimuth"] is not None
    # both sides water -> not 'high' even if close; expected 'medium' because used_radius <= 1000
    assert res["confidence"] in ("medium", "low", "high")
    # specifically we expect medium for this setup because coastline should be found in the first radii
    assert res["confidence"] == "medium"


def test_no_coastline_returns_low_confidence(monkeypatch):
    # override to always return empty (no coastline)
    monkeypatch.setattr(httpx, "post", make_post_no_coastline())
    res = o.resolve_beach_orientation(0.0, 0.0)
    assert res["facing_azimuth"] is None
    assert res["confidence"] == "low"
    assert "no coastline" in (res.get("note") or "").lower()


def test_overpass_exceptions_handled(monkeypatch):
    # Simulate httpx raising errors for all Overpass calls
    monkeypatch.setattr(httpx, "post", make_post_raise())
    # resolve_beach_orientation should not raise; it should return low confidence fallback
    res = o.resolve_beach_orientation(34.0, -118.0)
    assert res["facing_azimuth"] is None
    assert res["confidence"] == "low"


def test_is_point_water_returns_false_on_exception(monkeypatch):
    # _is_point_water should return False if httpx.post raises
    monkeypatch.setattr(httpx, "post", make_post_raise())
    result = o._is_point_water(34.0, -118.0)
    assert result is False
