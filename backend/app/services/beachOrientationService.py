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
        south, west, north, east = self._calculate_bbox(lat, lon, radius_m)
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

    def _calculate_bbox(self, lat: float, lon: float, radius_m: int) -> Tuple[float, float, float, float]:
        """Calculate bounding box (south, west, north, east) for a given radius in meters."""
        lat_deg = radius_m / 111000.0
        lon_deg = radius_m / (111000.0 * max(math.cos(math.radians(lat)), 0.0001))
        return lat - lat_deg, lon - lon_deg, lat + lat_deg, lon + lon_deg

    def _is_point_water(self, lat: float, lon: float) -> bool:
        """
        Versão otimizada da sua lógica:
        - Oceano aberto: não tem nada próximo
        - Terra: sempre tem algo próximo
        - Águas específicas: podem ter tags de água
        """
        
        # Primeira query: buscar QUALQUER elemento
        q_any = f"""[out:json][timeout:20];
        (
        nwr(around:{self.water_detection_radius},{lat},{lon});
        );
        out tags;"""
        
        try:
            r = httpx.post(self.overpass_url, data={"data": q_any}, timeout=float(self.water_timeout))
            r.raise_for_status()
            data = r.json()
            elements = data.get("elements", [])
            
            if not elements:
                # Nenhum elemento = oceano aberto
                return True
            
            # Se tem elementos, verificar se são de água
            return self._analyze_nearby_elements(elements)
            
        except Exception:
            return True

    def _analyze_nearby_elements(self, elements: List[Dict]) -> bool:
        """
        Analisa elementos próximos para determinar se o ponto está na água.
        """
        water_indicators = 0
        land_indicators = 0
        
        for element in elements:
            tags = element.get("tags", {})
            
            # Indicadores de água
            water_tags = [
                tags.get("natural") == "water",
                "water" in tags,
                "waterway" in tags,
                tags.get("place") in ["sea", "ocean", "bay", "strait"],
            ]
            
            if any(water_tags):
                water_indicators += 1
                continue
            
            # Indicadores de terra
            land_tags = [
                "landuse" in tags,
                "building" in tags,
                "highway" in tags,
                "amenity" in tags,
                tags.get("natural") in ["forest", "grassland", "scrub", "beach", "sand", "rock"],
                "man_made" in tags,
                "leisure" in tags,
                "tourism" in tags,
            ]
            
            if any(land_tags):
                land_indicators += 1
        
        # Decisão final
        if water_indicators > 0 and land_indicators == 0:
            return True  # Só água
        elif land_indicators > 0:
            return False  # Tem terra
        else:
            return True  # Ambíguo, assumir água

    def _fetch_beach_name_from_overpass(self, lat: float, lon: float, radius_m: int = 500) -> Optional[str]:
        """
        Query Overpass API to find beach/place names near the given coordinates.
        Searches for tourism=beach, natural=beach, and named places within radius.
        Returns the closest beach/place name or None if not found.
        """
        south, west, north, east = self._calculate_bbox(lat, lon, radius_m)
        
        # Query para buscar praias e locais nomeados
        q = f"""[out:json][timeout:20];
        (
          way[tourism=beach]({south},{west},{north},{east});
          node[tourism=beach]({south},{west},{north},{east});
          way[natural=beach]({south},{west},{north},{east});
          node[natural=beach]({south},{west},{north},{east});
          node[natural=beach_resort]({south},{west},{north},{east});
          way[name~".*Praia.*|.*Beach.*|.*Playa.*", i]({south},{west},{north},{east});
          node[name~".*Praia.*|.*Beach.*|.*Playa.*", i]({south},{west},{north},{east});
        );
        out center;"""
        
        try:
            r = httpx.post(self.overpass_url, data={"data": q}, timeout=float(self.coastline_timeout))
            r.raise_for_status()
            data = r.json()
            elements = data.get("elements", [])
            
            if not elements:
                return None
            
            # Encontrar o elemento mais próximo com um nome
            closest_name = None
            closest_distance = float("inf")
            current_point = Point(lon, lat)
            
            for element in elements:
                tags = element.get("tags", {})
                name = tags.get("name") or tags.get("alt_name")
                
                if not name:
                    continue
                
                # Obter coordenadas do elemento
                center = element.get("center")
                if center:
                    elem_point = Point(center["lon"], center["lat"])
                elif element.get("type") == "node":
                    elem_point = Point(element["lon"], element["lat"])
                else:
                    continue
                
                distance = current_point.distance(elem_point)
                if distance < closest_distance:
                    closest_distance = distance
                    closest_name = name
            
            return closest_name
            
        except Exception:
            return None

    # --- public API ---
    def resolve(self, lat: float, lon: float) -> Dict:
        """
        Try expanding bboxes and compute facing azimuth and confidence.
        Also retrieves the beach name if available.
        Returns the same dict shape as the previous top-level function so it's drop-in compatible.
        """
        lines = []
        used_radius = None
        for r in self.search_radii:
            els = self._overpass_query_coastline(lat, lon, r)
            ls = self._elements_to_linestrings(els)
            if ls:
                lines = ls
                used_radius = r
                break
        if not lines:
            location_info = self.get_country_and_region(lat, lon)
            return {
                "lat": lat,
                "lon": lon,
                "facing_azimuth": None,
                "confidence": "low",
                "beach_name": None,
                "country": location_info.get("country"),
                "region": location_info.get("region"),
                "note": "no coastline found"
            }

        seg = self._closest_segment_point_and_tangent(lines, lat, lon)
        if not seg:
            location_info = self.get_country_and_region(lat, lon)
            return {
                "lat": lat,
                "lon": lon,
                "facing_azimuth": None,
                "confidence": "low",
                "beach_name": None,
                "country": location_info.get("country"),
                "region": location_info.get("region"),
                "note": "could not compute tangent"
            }

        proj_point, tangent_point = seg
        proj_lat, proj_lon = proj_point
        tan_lat, tan_lon = tangent_point

        tangent_bearing = self._bearing_between(proj_lat, proj_lon, tan_lat, tan_lon)
        n1 = (tangent_bearing + 90) % 360
        n2 = (tangent_bearing - 90) % 360

        p1_lat, p1_lon = self._project_point(proj_lat, proj_lon, n1, self.projection_distance)
        p2_lat, p2_lon = self._project_point(proj_lat, proj_lon, n2, self.projection_distance)

        w1 = self._is_point_water(p1_lat, p1_lon)
        w2 = self._is_point_water(p2_lat, p2_lon)

        trys=0

        # Expand projection distance if both sides are the same (both water or both land)
        while w1 == w2 and trys < 3:
            self.projection_distance += self.projection_distance
            p1_lat, p1_lon = self._project_point(proj_lat, proj_lon, n1, self.projection_distance)
            p2_lat, p2_lon = self._project_point(proj_lat, proj_lon, n2, self.projection_distance)
            w1 = self._is_point_water(p1_lat, p1_lon)
            w2 = self._is_point_water(p2_lat, p2_lon)
            trys += 1

        if w1 and not w2:
            facing = n1
        elif w2 and not w1:
            facing = n2
        elif w1 and w2:
            facing = n1
        else:
            facing = n1

        if w1 == w2 or not used_radius:
            confidence = "low"
        elif used_radius and used_radius <= 300:
            confidence = "high"
        else:
            confidence = "medium"

        # Buscar o nome da praia
        beach_name = self.get_beach_name(lat, lon)

        # Buscar país e região
        location_info = self.get_country_and_region(lat, lon)
        country = location_info.get("country")
        region = location_info.get("region")

        return {
            "lat": lat,
            "lon": lon,
            "facing_azimuth": round(float(facing), 2) if facing is not None else None,
            "confidence": confidence,
            "beach_name": beach_name,
            "country": country,
            "region": region,
            "debug": {
                "used_radius_m": used_radius,
                "tangent_bearing": round(float(tangent_bearing), 2) if tangent_bearing is not None else None,
                "water_sides": [w1, w2],
                "samples": [[p1_lat, p1_lon], [p2_lat, p2_lon]],
            },
        }

    def get_beach_name(self, lat: float, lon: float, search_radius: int = 500) -> Optional[str]:
        """
        Get the name of the beach closest to the given coordinates.
        
        Args:
            lat: Latitude of the point
            lon: Longitude of the point
            search_radius: Search radius in meters (default: 500m)
        
        Returns:
            The name of the beach if found, None otherwise
        """
        return self._fetch_beach_name_from_overpass(lat, lon, search_radius)

    def _fetch_country_and_region_from_nominatim(self, lat: float, lon: float) -> Tuple[Optional[str], Optional[str]]:
        """
        Query Nominatim API (reverse geocoding) to find country and region.
        
        Args:
            lat: Latitude of the point
            lon: Longitude of the point
        
        Returns:
            Tuple of (country, region) or (None, None) if not found
        """
        nominatim_url = "https://nominatim.openstreetmap.org/reverse"
        
        params = {
            "format": "json",
            "lat": lat,
            "lon": lon,
            "zoom": 10,
        }
        
        try:
            r = httpx.get(nominatim_url, params=params, timeout=10.0)
            r.raise_for_status()
            data = r.json()
            
            address = data.get("address", {})
            country = address.get("country")
            
            # Try to get region/state information
            # Different countries have different keys
            region = (
                address.get("state") or  # USA, Australia, etc.
                address.get("province") or  # Some regions
                address.get("county") or  # UK
                address.get("region")  # Generic fallback
            )
            
            return country, region
            
        except Exception:
            return None, None

    def get_country_and_region(self, lat: float, lon: float) -> Dict[str, Optional[str]]:
        """
        Get the country and region/state for the given coordinates.
        
        Args:
            lat: Latitude of the point
            lon: Longitude of the point
        
        Returns:
            Dictionary with 'country' and 'region' keys
        """
        country, region = self._fetch_country_and_region_from_nominatim(lat, lon)
        return {
            "country": country,
            "region": region
        }

 
# Backwards-compatible module-level function used across the codebase/tests
def resolve_beach_orientation(lat: float, lon: float) -> Dict:
    svc = BeachOrientation()
    return svc.resolve(lat, lon)


def get_beach_name(lat: float, lon: float, search_radius: int = 500) -> Optional[str]:
    """
    Backwards-compatible module-level function to get beach name.
    
    Args:
        lat: Latitude of the point
        lon: Longitude of the point
        search_radius: Search radius in meters (default: 500m)
    
    Returns:
        The name of the beach if found, None otherwise
    """
    svc = BeachOrientation()
    return svc.get_beach_name(lat, lon, search_radius)


def get_country_and_region(lat: float, lon: float) -> Dict[str, Optional[str]]:
    """
    Backwards-compatible module-level function to get country and region.
    
    Args:
        lat: Latitude of the point
        lon: Longitude of the point
    
    Returns:
        Dictionary with 'country' and 'region' keys
    """
    svc = BeachOrientation()
    return svc.get_country_and_region(lat, lon)