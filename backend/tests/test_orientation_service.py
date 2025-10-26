import math
import pytest
import httpx

from app.services.beachOrientationService import BeachOrientation


class TestBeachOrientationSuite:
    """Test suite for BeachOrientation service"""

    def test_happy_path_resolve_beach_orientation(self, beach_orientation):
        """
        Real API call: should return a valid beach orientation.
        """
        lat = 34.0
        lon = -118.0
        res = beach_orientation.resolve(lat, lon)

        assert isinstance(res, dict)
        assert res["lat"] == lat and res["lon"] == lon
        assert res["facing_azimuth"] is None or (0.0 <= float(res["facing_azimuth"]) < 360.0)
        assert res["confidence"] in ["low", "medium", "high"]
        assert "debug" in res and isinstance(res["debug"], dict)
        assert "used_radius_m" in res["debug"]

    # def test_resolve_no_coastline(self, beach_orientation):
    #     """
    #     Real API call: when no coastline is found in middle of ocean.
    #     """
    #     res = beach_orientation.resolve(0.0, 0.0)
        
    #     assert isinstance(res, dict)
    #     assert res["confidence"] in ["low", "medium", "high"]

    # def test_resolve_portugal_coast(self, beach_orientation):
    #     """
    #     Real API call: resolve beach orientation for Portugal coast.
    #     """
    #     res = beach_orientation.resolve(37.0833, -8.6667)
        
    #     assert isinstance(res, dict)
    #     assert res["confidence"] in ["low", "medium", "high"]
    #     assert res["facing_azimuth"] is None or (0.0 <= float(res["facing_azimuth"]) < 360.0)

    # def test_is_point_water_real_api(self, beach_orientation):
    #     """
    #     Real API call: _is_point_water with actual Overpass query.
    #     """
    #     # Point in middle of ocean (should have water)
    #     result = beach_orientation._is_point_water(0.0, 0.0)
    #     assert isinstance(result, bool)

    # def test_bearing_and_project_roundtrip(self, beach_orientation):
    #     """
    #     Project a point, then compute bearing back and ensure approximate roundtrip.
    #     """
    #     lat = 10.0
    #     lon = 20.0
    #     az = 123.45
    #     d = 5000.0  # meters

    #     p_lat, p_lon = beach_orientation._project_point(lat, lon, az, d)
    #     # bearing from origin to projected point should be ~az
    #     b = beach_orientation._bearing_between(lat, lon, p_lat, p_lon)
    #     assert pytest.approx(az, rel=1e-3) == b

    # def test_elements_to_linestrings_conversion(self, beach_orientation):
    #     """
    #     Ensure _elements_to_linestrings converts simple geometry correctly.
    #     """
    #     elements = [
    #         {
    #             "geometry": [
    #                 {"lat": 0.0, "lon": 0.0},
    #                 {"lat": 0.0, "lon": 1.0},
    #                 {"lat": 0.0, "lon": 2.0},
    #             ]
    #         }
    #     ]
    #     lines = beach_orientation._elements_to_linestrings(elements)
    #     assert isinstance(lines, list) and len(lines) == 1

    # def test_closest_segment_point_and_tangent(self, beach_orientation):
    #     """
    #     Test finding closest segment point and tangent.
    #     """
    #     elements = [
    #         {
    #             "geometry": [
    #                 {"lat": 0.0, "lon": 0.0},
    #                 {"lat": 0.0, "lon": 1.0},
    #                 {"lat": 0.0, "lon": 2.0},
    #             ]
    #         }
    #     ]
    #     lines = beach_orientation._elements_to_linestrings(elements)
        
    #     # point near the middle of the line
    #     lat = 0.001
    #     lon = 1.0
    #     seg = beach_orientation._closest_segment_point_and_tangent(lines, lat, lon)
    #     assert seg is not None
        
    #     proj_point, tangent_point = seg
    #     assert isinstance(proj_point, tuple) and len(proj_point) == 2
    #     assert isinstance(tangent_point, tuple) and len(tangent_point) == 2

    # def test_closest_segment_no_lines(self, beach_orientation):
    #     """
    #     Test with empty linestrings list returns None.
    #     """
    #     seg = beach_orientation._closest_segment_point_and_tangent([], 0.0, 0.0)
    #     assert seg is None

    # def test_bearing_east_direction(self, beach_orientation):
    #     """
    #     Test bearing to east from (0,0) to (0,1) should be ~90 deg.
    #     """
    #     b = beach_orientation._bearing_between(0.0, 0.0, 0.0, 1.0)
    #     assert pytest.approx(90.0, abs=1.0) == b

    # def test_bearing_north_direction(self, beach_orientation):
    #     """
    #     Test bearing to north from (0,0) to (1,0) should be ~0 deg.
    #     """
    #     b = beach_orientation._bearing_between(0.0, 0.0, 1.0, 0.0)
    #     assert pytest.approx(0.0, abs=1.0) == b

    # def test_project_point_returns_tuple(self, beach_orientation):
    #     """
    #     Test that _project_point returns proper lat/lon tuple.
    #     """
    #     lat, lon = beach_orientation._project_point(10.0, 20.0, 45.0, 1000.0)
    #     assert isinstance(lat, float) and isinstance(lon, float)
    #     assert -90 <= lat <= 90
    #     assert -180 <= lon <= 180