# orientation service refactored into a ClassOrientation while keeping a backwards-compatible
# resolve_beach_orientation() wrapper for existing callers/tests.
import math
from typing import Optional, Tuple, List, Dict

import httpx
from shapely.geometry import LineString, Point
from shapely.ops import nearest_points
from pyproj import Geod

from app.config import get_settings

GEOD = Geod(ellps="WGS84")


class BeachOrientation:
    """
    Encapsulates coastline lookup and beach-facing azimuth resolution.

    Usage:
        svc = BeachOrientation()
        out = svc.resolve(lat, lon)
    """

    def __init__(self, overpass_url: Optional[str] = None, geod: Optional[Geod] = None):
        settings = get_settings()
        self.overpass_url = overpass_url or settings.overpass_url
        self.geod = geod or GEOD
        self.search_radii = [int(r.strip()) for r in settings.beach_search_radii.split(",")]
        self.projection_distance = settings.beach_projection_distance
        self.water_detection_radius = settings.beach_water_detection_radius
        self.coastline_timeout = settings.overpass_coastline_timeout
        self.water_timeout = settings.overpass_water_timeout

    # --- helpers (converted from module-level functions) ---
    def _overpass_query_coastline(self, lat: float, lon: float, radius_m: int) -> List[Dict]:
        lat_deg = radius_m / 111000.0
        lon_deg = radius_m / (111000.0 * max(math.cos(math.radians(lat)), 0.0001))
        south = lat - lat_deg
        north = lat + lat_deg
        west = lon - lon_deg
        east = lon + lon_deg

        q = f"[out:json][timeout:25];(way[natural=coastline]({south},{west},{north},{east}););out geom;"
        try:
            r = httpx.post(self.overpass_url, data={"data": q}, timeout=float(self.coastline_timeout))
            r.raise_for_status()
            data = r.json()
            return data.get("elements", [])
        except Exception:
            return []

    def _elements_to_linestrings(self, elements: List[Dict]) -> List[LineString]:
        lines = []
        for el in elements:
            geom = el.get("geometry")
            if not geom:
                continue
            coords = [(pt["lon"], pt["lat"]) for pt in geom]
            if len(coords) >= 2:
                lines.append(LineString(coords))
        return lines

    def _closest_segment_point_and_tangent(self, lines: List[LineString], lat: float, lon: float) -> Optional[Tuple[Tuple[float, float], Tuple[float, float]]]:
        """Return ((proj_lat, proj_lon), (tangent_lat, tangent_lon))"""
        p = Point(lon, lat)
        best_linestr = None
        best_dist = float("inf")
        for ls in lines:
            d = ls.distance(p)
            if d < best_dist:
                best_dist = d
                best_linestr = ls
        if not best_linestr:
            return None

        projected = best_linestr.interpolate(best_linestr.project(p))
        coords = list(best_linestr.coords)

        min_seg_idx = None
        min_seg_dist = float('inf')
        for i in range(len(coords) - 1):
            seg = LineString([coords[i], coords[i + 1]])
            d = seg.distance(projected)
            if d < min_seg_dist:
                min_seg_dist = d
                min_seg_idx = i
        if min_seg_idx is None:
            return None

        i = min_seg_idx
        i0 = max(0, i - 1)
        i1 = min(len(coords) - 1, i + 2)
        p0 = coords[i0]
        p1 = coords[i1]
        return ((projected.y, projected.x), (p1[1], p1[0]))

    def _bearing_between(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        az12, az21, dist = self.geod.inv(lon1, lat1, lon2, lat2)
        return az12 % 360.0

    def _project_point(self, lat: float, lon: float, azimuth: float, distance_m: float) -> Tuple[float, float]:
        lon2, lat2, _ = self.geod.fwd(lon, lat, azimuth, distance_m)
        return lat2, lon2

    def _is_point_water(self, lat: float, lon: float) -> bool:
        lat_deg = self.water_detection_radius / 111000.0
        lon_deg = self.water_detection_radius / (111000.0 * max(math.cos(math.radians(lat)), 0.0001))
        south = lat - lat_deg
        north = lat + lat_deg
        west = lon - lon_deg
        east = lon + lon_deg
        q = f"[out:json][timeout:15];(way[natural=water]({south},{west},{north},{east});way[water]({south},{west},{north},{east});way[waterway]({south},{west},{north},{east}););out;"
        try:
            r = httpx.post(self.overpass_url, data={"data": q}, timeout=float(self.water_timeout))
            r.raise_for_status()
            data = r.json()
            elems = data.get("elements", [])
            return len(elems) > 0
        except Exception:
            return False
        
    def _average_coast_normal(
        self,
        linestr: LineString,
        proj_point: Point,
        window_m: float = 100.0,
        max_points: int = 5
    ) -> Optional[float]:
        """
        Compute an averaged normal to coastline near the projected point.
        Uses up to `max_points` evenly spaced points within ±window_m.

        Returns the azimuth (in degrees) of the normal vector pointing seaward.
        """

        # Converte o raio da janela de metros para graus (~111km por grau)
        window_deg = window_m / 111000.0

        # Distância acumulada ao longo da linha
        distances = [linestr.project(Point(p)) for p in linestr.coords]
        proj_d = linestr.project(proj_point)

        # Filtra pontos dentro da janela
        window_coords = [
            p for d, p in zip(distances, linestr.coords)
            if abs(d - proj_d) < window_deg
        ]

        # Se não há pontos suficientes, retorna None
        if len(window_coords) < 2:
            return None

        # ⚙️ Limita a amostragem a no máximo `max_points` pontos
        if len(window_coords) > max_points:
            step = len(window_coords) / max_points
            window_coords = [window_coords[int(i * step)] for i in range(max_points)]

        # Calcula normais de cada segmento
        bearings = []
        for p1, p2 in zip(window_coords[:-1], window_coords[1:]):
            lon1, lat1 = p1
            lon2, lat2 = p2
            fwd_az, _, _ = self.geod.inv(lon1, lat1, lon2, lat2)
            bearings.append((fwd_az + 90.0) % 360.0)

        # Média circular das normais
        if not bearings:
            return None

        mean_x = sum(math.cos(math.radians(b)) for b in bearings) / len(bearings)
        mean_y = sum(math.sin(math.radians(b)) for b in bearings) / len(bearings)
        return (math.degrees(math.atan2(mean_y, mean_x)) + 360.0) % 360.0


    def resolve(self, lat: float, lon: float) -> Dict:
        """
        Try expanding bboxes and compute facing azimuth and confidence.
        Returns the same dict shape as the previous top-level function so it's drop-in compatible.
        """
        lines = []
        used_radius = None
        # Try each search radius until coastline is found then break
        for r in self.search_radii:
            els = self._overpass_query_coastline(lat, lon, r)
            ls = self._elements_to_linestrings(els)
            if ls:
                lines = ls
                used_radius = r
                break
        if not lines:
            return {
                "lat": lat,
                "lon": lon,
                "facing_azimuth": None,
                "confidence": "low",
                "note": "no coastline found"
            }

        seg = self._closest_segment_point_and_tangent(lines, lat, lon)
        if not seg:
            return {
                "lat": lat,
                "lon": lon,
                "facing_azimuth": None,
                "confidence": "low",
                "note": "could not compute tangent"
            }

        proj_point, tangent_point = seg
        proj_lat, proj_lon = proj_point
        tan_lat, tan_lon = tangent_point

        # --- 🔹 NEW: usar média de normais em vez de um único segmento ---
        avg_normal = None
        if lines:
            best_linestr = lines[0]  # usa a primeira linha relevante
            avg_normal = self._average_coast_normal(
                best_linestr,
                Point(proj_lon, proj_lat),
                window_m=200.0,
                max_points=5
            )

        # Se a média falhar, usa fallback com tangente antiga
        if avg_normal is not None:
            n1 = avg_normal
            n2 = (avg_normal + 180) % 360
            tangent_bearing = avg_normal
        else:
            tangent_bearing = self._bearing_between(proj_lat, proj_lon, tan_lat, tan_lon)
            n1 = (tangent_bearing + 90) % 360
            n2 = (tangent_bearing - 90) % 360
        # ------------------------------------------------------------

        p1_lat, p1_lon = self._project_point(proj_lat, proj_lon, n1, self.projection_distance)
        p2_lat, p2_lon = self._project_point(proj_lat, proj_lon, n2, self.projection_distance)

        w1 = self._is_point_water(p1_lat, p1_lon)
        w2 = self._is_point_water(p2_lat, p2_lon)

        if w1 and not w2:
            facing = n1
        elif w2 and not w1:
            facing = n2
        elif w1 and w2:
            facing = n1
        else:
            facing = n1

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
            "debug": {
                "used_radius_m": used_radius,
                "tangent_bearing": round(float(tangent_bearing), 2) if tangent_bearing is not None else None,
                "water_sides": [w1, w2],
                "samples": [[p1_lat, p1_lon], [p2_lat, p2_lon]],
                # 🔹 adiciona info para debugging do novo método
                "used_avg_normal": avg_normal is not None,
            },
        }



# Backwards-compatible module-level function used across the codebase/tests
def resolve_beach_orientation(lat: float, lon: float) -> Dict:
    svc = BeachOrientation()
    return svc.resolve(lat, lon)