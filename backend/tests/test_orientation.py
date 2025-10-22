import httpx
from app.services.orientation import resolve_beach_orientation

class TestOrientation:
    def test_resolve_beach_orientation_basic(self):
        """
        Basic end-to-end call to resolve_beach_orientation using the conftest mock.
        The mock returns a coastline and two water checks that make one side water and the other not,
        which should result in a numeric facing_azimuth and 'high' confidence (small radius).
        """
        lat = 34.0
        lon = -118.0

        res = resolve_beach_orientation(lat, lon)

        assert isinstance(res, dict)
        assert res["lat"] == lat
        assert res["lon"] == lon

        # facing azimuth should be present and within 0..360
        assert res["facing_azimuth"] is not None
        assert 0.0 <= float(res["facing_azimuth"]) < 360.0

        # conftest fixture returns coastline at the first radius so expect "high" confidence
        assert res["confidence"] == "high"

        # debug info should be available
        assert "debug" in res and isinstance(res["debug"], dict)
        assert "used_radius_m" in res["debug"]

    def test_no_coastline_returns_low_confidence(self, monkeypatch):
        """
        Simulate Overpass returning no coastline elements -> should return low confidence and no facing azimuth.
        This test overrides the autouse mock with a function that always returns empty elements.
        """
        class EmptyResponse:
            def json(self): return {"elements": []}
            def raise_for_status(self): return None

        def post_empty(*args, **kwargs):
            return EmptyResponse()

        # override httpx.post to always return empty results
        monkeypatch.setattr(httpx, "post", post_empty)

        res = resolve_beach_orientation(0.0, 0.0)
        assert res["facing_azimuth"] is None
        assert res["confidence"] == "low"
