import math
import pytest
import httpx

from app.services.beachOrientationService import BeachOrientation
from tests.conftest import (
    MockResponse,
    COASTLINE_GEOM,
    EMPTY_ELEMS,
    make_post_both_water,
    make_post_no_coastline,
    make_post_raise,
)


class TestBeachOrientationSuite:
    """Test suite for BeachOrientation service"""

    def test_happy_path_resolve_beach_orientation(self, beach_orientation):
        """
        Default autouse mock should return a coastline and asymmetric water sampling:
        expect facing_azimuth and high confidence for small radius.
        """
        lat = 34.0
        lon = -118.0
        res = beach_orientation.resolve(lat, lon)

        assert isinstance(res, dict)
        assert res["lat"] == lat and res["lon"] == lon
        assert res["facing_azimuth"] is not None
        assert 0.0 <= float(res["facing_azimuth"]) < 360.0
        assert res["confidence"] == "high"
        assert "debug" in res and isinstance(res["debug"], dict)
        assert "used_radius_m" in res["debug"]

    def test_resolve_no_coastline(self, monkeypatch, beach_orientation):
        """
        When no coastline is found, should return low confidence result.
        """
        monkeypatch.setattr(httpx, "post", make_post_no_coastline())
        res = beach_orientation.resolve(0.0, 0.0)
        
        assert res["facing_azimuth"] is None
        assert res["confidence"] == "low"
        assert "no coastline found" in res.get("note", "").lower()

    def test_resolve_both_water(self, monkeypatch, beach_orientation):
        """
        When both sides detect water, facing should still be set.
        """
        monkeypatch.setattr(httpx, "post", make_post_both_water())
        res = beach_orientation.resolve(34.0, -118.0)
        
        assert res["facing_azimuth"] is not None
        assert res["confidence"] in ["low", "medium", "high"]

    def test_is_point_water_returns_false_on_exception(self, monkeypatch, beach_orientation):
        """
        _is_point_water should return False if the Overpass request raises an exception.
        """
        monkeypatch.setattr(httpx, "post", make_post_raise())
        assert beach_orientation._is_point_water(0.0, 0.0) is False

    def test_bearing_and_project_roundtrip(self, beach_orientation):
        """
        Project a point, then compute bearing back and ensure approximate roundtrip.
        """
        lat = 10.0
        lon = 20.0
        az = 123.45
        d = 5000.0  # meters

        p_lat, p_lon = beach_orientation._project_point(lat, lon, az, d)
        # bearing from origin to projected point should be ~az
        b = beach_orientation._bearing_between(lat, lon, p_lat, p_lon)
        assert pytest.approx(az, rel=1e-3) == b

    def test_elements_to_linestrings_conversion(self, beach_orientation):
        """
        Ensure _elements_to_linestrings converts simple geometry correctly.
        """
        elements = [
            {
                "geometry": [
                    {"lat": 0.0, "lon": 0.0},
                    {"lat": 0.0, "lon": 1.0},
                    {"lat": 0.0, "lon": 2.0},
                ]
            }
        ]
        lines = beach_orientation._elements_to_linestrings(elements)
        assert isinstance(lines, list) and len(lines) == 1

    def test_closest_segment_point_and_tangent(self, beach_orientation):
        """
        Test finding closest segment point and tangent.
        """
        elements = [
            {
                "geometry": [
                    {"lat": 0.0, "lon": 0.0},
                    {"lat": 0.0, "lon": 1.0},
                    {"lat": 0.0, "lon": 2.0},
                ]
            }
        ]
        lines = beach_orientation._elements_to_linestrings(elements)
        
        # point near the middle of the line
        lat = 0.001
        lon = 1.0
        seg = beach_orientation._closest_segment_point_and_tangent(lines, lat, lon)
        assert seg is not None
        
        proj_point, tangent_point = seg
        assert isinstance(proj_point, tuple) and len(proj_point) == 2
        assert isinstance(tangent_point, tuple) and len(tangent_point) == 2

    def test_closest_segment_no_lines(self, beach_orientation):
        """
        Test with empty linestrings list returns None.
        """
        seg = beach_orientation._closest_segment_point_and_tangent([], 0.0, 0.0)
        assert seg is None

    def test_bearing_east_direction(self, beach_orientation):
        """
        Test bearing to east from (0,0) to (0,1) should be ~90 deg.
        """
        b = beach_orientation._bearing_between(0.0, 0.0, 0.0, 1.0)
        assert pytest.approx(90.0, abs=1.0) == b

    def test_bearing_north_direction(self, beach_orientation):
        """
        Test bearing to north from (0,0) to (1,0) should be ~0 deg.
        """
        b = beach_orientation._bearing_between(0.0, 0.0, 1.0, 0.0)
        assert pytest.approx(0.0, abs=1.0) == b

    def test_project_point_returns_tuple(self, beach_orientation):
        """
        Test that _project_point returns proper lat/lon tuple.
        """
        lat, lon = beach_orientation._project_point(10.0, 20.0, 45.0, 1000.0)
        assert isinstance(lat, float) and isinstance(lon, float)
        assert -90 <= lat <= 90
        assert -180 <= lon <= 180