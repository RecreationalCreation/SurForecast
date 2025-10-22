# orientation service: queries Overpass, computes nearest coastline tangent and ocean-facing azimuth
import math
from typing import Optional, Tuple, List, Dict

import httpx
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from pyproj import Geod

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
GEOD = Geod(ellps="WGS84")

def _overpass_query_coastline(lat: float, lon: float, radius_m: int) -> List[Dict]:
    # build bbox around point with approximate degree offsets (~111km per deg lat)
    lat_deg = radius_m / 111000.0
    lon_deg = radius_m / (111000.0 * max(math.cos(math.radians(lat)), 0.0001))
    south = lat - lat_deg
    north = lat + lat_deg
    west = lon - lon_deg
    east = lon + lon_deg

    # Overpass QL: find ways with natural=coastline within bbox
    q = f"[out:json][timeout:25];(way[natural=coastline]({south},{west},{north},{east}););out geom;"
    try:
        r = httpx.post(OVERPASS_URL, data={"data": q}, timeout=30.0)
        r.raise_for_status()
        data = r.json()
        return data.get("elements", [])
    except Exception:
        return []

def _elements_to_linestrings(elements: List[Dict]) -> List[LineString]:
    lines = []
    for el in elements:
        geom = el.get("geometry")
        if not geom:
            continue
        coords = [(pt["lon"], pt["lat"]) for pt in geom]
        if len(coords) >= 2:
            lines.append(LineString(coords))
    return lines

def _closest_segment_point_and_tangent(lines: List[LineString], lat: float, lon: float) -> Optional[Tuple[Tuple[float,float], Tuple[float,float]]]:
    """Return (closest_point (lat,lon), tangent_vector_point2 (lat,lon)) - two points used to compute tangent bearing"""
    p = Point(lon, lat)
    best = None
    best_dist = float("inf")
    best_linestr = None
    for ls in lines:
        d = ls.distance(p)
        if d < best_dist:
            best_dist = d
            best_linestr = ls
    if not best_linestr:
        return None

    # project point on line and find nearest vertex index
    projected = best_linestr.interpolate(best_linestr.project(p))
    # find nearest segment by searching along coords
    coords = list(best_linestr.coords)
    # find the segment index where projected lies between coords[i] and coords[i+1]
    proj_x, proj_y = projected.x, projected.y
    # naive closest segment search
    min_seg_idx = None
    min_seg_dist = float('inf')
    for i in range(len(coords)-1):
        seg = LineString([coords[i], coords[i+1]])
        d = seg.distance(projected)
        if d < min_seg_dist:
            min_seg_dist = d
            min_seg_idx = i
    if min_seg_idx is None:
        return None

    # choose two points around the segment to compute tangent: take point before and after midpoint
    i = min_seg_idx
    # pick indices safely
    i0 = max(0, i-1)
    i1 = min(len(coords)-1, i+2)
    p0 = coords[i0]
    p1 = coords[i1]
    # shapely coords are (x=lon, y=lat). Convert to (lat, lon) tuples for geod functions consistency
    return ((projected.y, projected.x), (p1[1], p1[0]))

def _bearing_between(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return bearing from point1 to point2 in degrees (0-360)"""
    az12, az21, dist = GEOD.inv(lon1, lat1, lon2, lat2)
    az = az12 % 360.0
    return az

def _project_point(lat: float, lon: float, azimuth: float, distance_m: float) -> Tuple[float, float]:
    lon2, lat2, _ = GEOD.fwd(lon, lat, azimuth, distance_m)
    return lat2, lon2

def _is_point_water(lat: float, lon: float, radius_m: int = 50) -> bool:
    # Heuristic: query Overpass for water features near the point
    lat_deg = radius_m / 111000.0
    lon_deg = radius_m / (111000.0 * max(math.cos(math.radians(lat)), 0.0001))
    south = lat - lat_deg
    north = lat + lat_deg
    west = lon - lon_deg
    east = lon + lon_deg
    q = f"[out:json][timeout:15];(way[natural=water]({south},{west},{north},{east});way[water]({south},{west},{north},{east});way[waterway]({south},{west},{north},{east}););out;"
    try:
        r = httpx.post(OVERPASS_URL, data={"data": q}, timeout=15.0)
        r.raise_for_status()
        data = r.json()
        elems = data.get("elements", [])
        return len(elems) > 0
    except Exception:
        return False

def resolve_beach_orientation(lat: float, lon: float) -> Dict:
    """Main entry: try expanding bboxes and compute facing azimuth and confidence"""
    # Try multiple radii (meters)
    radii = [100, 300, 1000, 3000]
    lines = []
    used_radius = None
    for r in radii:
        els = _overpass_query_coastline(lat, lon, r)
        ls = _elements_to_linestrings(els)
        if ls:
            lines = ls
            used_radius = r
            break
    if not lines:
        return {"lat": lat, "lon": lon, "facing_azimuth": None, "confidence": "low", "note": "no coastline found"}

    seg = _closest_segment_point_and_tangent(lines, lat, lon)
    if not seg:
        return {"lat": lat, "lon": lon, "facing_azimuth": None, "confidence": "low", "note": "could not compute tangent"}

    proj_point, tangent_point = seg
    proj_lat, proj_lon = proj_point
    tan_lat, tan_lon = tangent_point

    # compute tangent bearing from projected point to tangent_point
    tangent_bearing = _bearing_between(proj_lat, proj_lon, tan_lat, tan_lon)
    # two normals
    n1 = (tangent_bearing + 90) % 360
    n2 = (tangent_bearing - 90) % 360

    # sample points 200m along normals
    d = 200
    p1_lat, p1_lon = _project_point(proj_lat, proj_lon, n1, d)
    p2_lat, p2_lon = _project_point(proj_lat, proj_lon, n2, d)

    # check which side has water
    w1 = _is_point_water(p1_lat, p1_lon)
    w2 = _is_point_water(p2_lat, p2_lon)

    if w1 and not w2:
        facing = n1
    elif w2 and not w1:
        facing = n2
    elif w1 and w2:
        # ambiguous: both sides water (island/strip) -> pick n1 and low confidence
        facing = n1
    else:
        # no water detected: fallback to tangent outward (pick n1) with low confidence
        facing = n1

    # confidence heuristic
    if used_radius and used_radius <= 300 and (w1 != w2):
        confidence = "high"
    elif used_radius and used_radius <= 1000:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "lat": lat,
        "lon": lon,
        "facing_azimuth": round(float(facing), 2) if facing is not None else None,
        "confidence": confidence,
        "debug": {"used_radius_m": used_radius, "tangent_bearing": round(float(tangent_bearing), 2) if tangent_bearing is not None else None, "water_sides": [w1, w2], "samples": [[p1_lat, p1_lon], [p2_lat, p2_lon]]}
    }