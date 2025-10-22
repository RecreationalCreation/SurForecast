import httpx
import pytest
from shapely.geometry import LineString # type: ignore

from app.services import orientation as o
from app.services.orientation import resolve_beach_orientation

# import the helper factories from conftest (they are top-level names in the conftest module)
from tests import conftest as tc  # used only to reference make_post_* factories

class TestOrientationSuite:
    """
    Consolidated test suite for the orientation service.
    Behavioral tests (Overpass-mock driven) and unit tests for helper functions are grouped here.
    """

    # -- Behavioral tests --

    def test_happy_path_resolve_beach_orientation(self):
        """
        Default autouse mock (from conftest) returns a coastline and asymmetric water sampling:
        expect facing_azimuth and high confidence for small radius.
        """
        lat = 34.0
        lon = -118.0
        res = resolve_beach_orientation(lat, lon)

        assert isinstance(res, dict)
        assert res["lat"] == lat and res["lon"] == lon
        assert res["facing_azimuth"] is not None
        assert 0.0 <= float(res["facing_azimuth"]) < 360.0
        assert res["confidence"] == "high"
        assert "debug" in res and isinstance(res["debug"], dict)
        assert "used_radius_m" in res["debug"]

    def test_no_coastline_returns_low_confidence(self, monkeypatch):
        """
        Simulate Overpass returning no coastline elements -> low confidence, no facing azimuth.
        """
        monkeypatch.setattr(httpx, "post", tc.make_post_no_coastline())
        res = resolve_beach_orientation(0.0, 0.0)
        assert res["facing_azimuth"] is None
        assert res["confidence"] == "low"
        assert "no coastline" in (res.get("note") or "").lower()

    def test_both_sides_water_yields_medium_confidence(self, monkeypatch):
        """
        If both sampled sides are water, the result is ambiguous -> medium confidence when coastline found early.
        """
        monkeypatch.setattr(httpx, "post", tc.make_post_both_water())
        res = resolve_beach_orientation(34.0, -118.0)
        assert isinstance(res, dict)
        assert res["facing_azimuth"] is not None
        # per current heuristic we expect "medium" for this scenario
        assert res["confidence"] == "medium"

    def test_overpass_exceptions_handled(self, monkeypatch):
        """
        If httpx.post raises, functions should gracefully fallback to low confidence.
        """
        monkeypatch.setattr(httpx, "post", tc.make_post_raise())
        res = resolve_beach_orientation(34.0, -118.0)
        assert res["facing_azimuth"] is None
        assert res["confidence"] == "low"

    def test_is_point_water_returns_false_on_exception(self, monkeypatch):
        """
        _is_point_water should return False if the Overpass call raises an exception.
        """
        monkeypatch.setattr(httpx, "post", tc.make_post_raise())
        assert o._is_point_water(34.0, -118.0) is False

    # -- Unit / helper tests --

    def test_bearing_and_project_roundtrip(self):
        """
        Project a point by azimuth+distance then compute bearing back; results should align.
        """
        lat0, lon0 = 34.0, -118.0
        az = 123.45
        dist = 500.0
        lat2, lon2 = o._project_point(lat0, lon0, az, dist)
        az_back = o._bearing_between(lat0, lon0, lat2, lon2)
        assert abs(((az_back - az + 180) % 360) - 180) < 0.75 or abs((az_back - az) % 360) < 0.75

    def test_elements_to_linestrings_and_closest_segment(self):
        """
        Ensure elements-to-linestrings conversion and closest-segment logic return sensible results.
        """
        elements = [
            {"type": "way", "geometry": [{"lat": 33.999, "lon": -118.001}, {"lat": 34.001, "lon": -117.999}]}
        ]
        lines = o._elements_to_linestrings(elements)
        assert isinstance(lines, list) and len(lines) == 1
        assert isinstance(lines[0], LineString)

        res = o._closest_segment_point_and_tangent(lines, 34.0, -118.0)
        assert res is not None
        proj_point, tangent_point = res
        proj_lat, proj_lon = proj_point
        assert abs(proj_lat - 34.0) < 0.01
        assert abs(proj_lon - -118.0) < 0.01
        assert isinstance(tangent_point, tuple) and len(tangent_point) == 2

    def test_bearing_known_directions(self):
        az_east = o._bearing_between(0.0, 0.0, 0.0, 1.0)
        assert abs((az_east - 90.0 + 180) % 360 - 180) < 0.5

        az_north = o._bearing_between(0.0, 0.0, 1.0, 0.0)
        assert abs((az_north - 0.0 + 180) % 360 - 180) < 0.5