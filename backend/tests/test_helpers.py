import math
from app.services import orientation as o
from shapely.geometry import LineString


def test_bearing_and_project_roundtrip():
    """
    Project a point at a given azimuth and distance, then measure the bearing
    back from the origin to the projected point. They should match (within tolerance).
    """
    lat0, lon0 = 34.0, -118.0
    az = 123.45
    dist = 500.0  # meters

    lat2, lon2 = o._project_point(lat0, lon0, az, dist)
    # compute bearing from origin to projected point
    az_back = o._bearing_between(lat0, lon0, lat2, lon2)
    assert abs(((az_back - az + 180) % 360) - 180) < 0.75 or abs((az_back - az) % 360) < 0.75


def test_elements_to_linestrings_and_closest_segment():
    """
    Ensure geometry conversion works and finding the closest segment/tangent returns expected shapes.
    """
    # create a single way geometry roughly matching coastline orientation used elsewhere
    elements = [
        {"type": "way", "geometry": [{"lat": 33.999, "lon": -118.001}, {"lat": 34.001, "lon": -117.999}]}
    ]
    lines = o._elements_to_linestrings(elements)
    assert isinstance(lines, list) and len(lines) == 1
    assert isinstance(lines[0], LineString)

    # point near the center
    res = o._closest_segment_point_and_tangent(lines, 34.0, -118.0)
    assert res is not None
    proj_point, tangent_point = res
    # projected point should be near the input
    proj_lat, proj_lon = proj_point
    assert abs(proj_lat - 34.0) < 0.01
    assert abs(proj_lon - -118.0) < 0.01
    # tangent point should be a lat/lon tuple
    assert isinstance(tangent_point, tuple) and len(tangent_point) == 2


def test_bearing_known_directions():
    # from (0,0) to (0,1) should be approximately East (90 deg)
    az = o._bearing_between(0.0, 0.0, 0.0, 1.0)
    assert abs((az - 90.0 + 180) % 360 - 180) < 0.5

    # from (0,0) to (1,0) should be approximately North (0 deg)
    az2 = o._bearing_between(0.0, 0.0, 1.0, 0.0)
    assert abs((az2 - 0.0 + 180) % 360 - 180) < 0.5
