"""
OpenStreetMap Beach Resolver

Handles ALL geographic name resolution via OpenStreetMap Nominatim API.
This service is responsible for converting beach names to coordinates.

Key responsibilities:
- Query OSM Nominatim for beach locations
- Generate name variations to improve search results
- Select best match from multiple results
- Extract country and region from OSM address
- Cache results to avoid duplicate API calls
- Handle OSM API errors gracefully

Note: This service does NOT calculate orientation.
That is the responsibility of BeachOrientation service.
"""

import logging
import httpx
from typing import Dict, Any, List, Optional
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class OSMResolutionError(Exception):
    """Raised when OSM cannot resolve a beach name"""
    pass


class OSMBeachResolver:
    """
    Service to resolve beach names to geographic coordinates using OpenStreetMap.
    
    This is a PURE geographic name resolver with intelligent matching:
    - Input: Beach name (string), optional country
    - Output: {beach_name, lat, lon, country, region, osm_id, osm_type, alternatives}
    - Does NOT calculate orientation (that's BeachOrientation's job)
    
    Features:
    - Name variation generation (e.g., "Luz" → "Praia da Luz", "Luz Beach")
    - Smart result selection based on type and name similarity
    - Alternative suggestions
    - In-memory cache to avoid duplicate API calls
    - Filters for coastal/beach features
    - Extracts country and region from OSM address
    - Reverse geocoding support
    """
    
    # Preferred place types for beaches (in order of preference)
    PREFERRED_TYPES = ["beach", "coastline", "bay", "cove", "cape"]
    
    # Beach name prefixes by language
    BEACH_PREFIXES = {
        "en": ["Beach", "Bay", "Cove"],
        "pt": ["Praia", "Praia da", "Praia de", "Praia do"],
        "es": ["Playa", "Playa de", "Playa del"],
        "fr": ["Plage", "Plage de"],
        "it": ["Spiaggia", "Spiaggia di"],
        "de": ["Strand"]
    }
    
    def __init__(self):
        """Initialize OSM resolver with empty cache"""
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._base_url = "https://nominatim.openstreetmap.org/search"
        self._reverse_url = "https://nominatim.openstreetmap.org/reverse"
    
    def _generate_name_variations(self, beach_name: str, country: Optional[str] = None) -> List[str]:
        """
        Generate variations of beach name to improve search results.
        
        Args:
            beach_name: Original beach name
            country: Optional country to determine language prefixes
        
        Returns:
            List of name variations to try
        
        Example:
            _generate_name_variations("Luz", "Portugal")
            → ["Luz", "Praia da Luz", "Luz Beach", "Praia de Luz", "Luz, Portugal"]
        """
        variations = [beach_name]
        
        # Determine which prefixes to use based on country
        if country:
            country_lower = country.lower()
            if "portug" in country_lower:
                prefixes = self.BEACH_PREFIXES["pt"] + self.BEACH_PREFIXES["en"]
            elif "spain" in country_lower or "españa" in country_lower:
                prefixes = self.BEACH_PREFIXES["es"] + self.BEACH_PREFIXES["en"]
            elif "france" in country_lower or "frança" in country_lower:
                prefixes = self.BEACH_PREFIXES["fr"] + self.BEACH_PREFIXES["en"]
            elif "ital" in country_lower:
                prefixes = self.BEACH_PREFIXES["it"] + self.BEACH_PREFIXES["en"]
            elif "german" in country_lower or "deutsch" in country_lower:
                prefixes = self.BEACH_PREFIXES["de"] + self.BEACH_PREFIXES["en"]
            else:
                prefixes = self.BEACH_PREFIXES["en"]
        else:
            # Use all prefixes if no country specified
            prefixes = []
            for lang_prefixes in self.BEACH_PREFIXES.values():
                prefixes.extend(lang_prefixes)
        
        # Add prefixed variations
        for prefix in prefixes:
            if not beach_name.lower().startswith(prefix.lower()):
                variations.append(f"{prefix} {beach_name}")
        
        # Add country suffix if provided
        if country:
            variations.append(f"{beach_name}, {country}")
        
        # Remove duplicates while preserving order
        seen = set()
        unique_variations = []
        for var in variations:
            var_lower = var.lower()
            if var_lower not in seen:
                seen.add(var_lower)
                unique_variations.append(var)
        
        return unique_variations
    
    async def _search_nominatim(self, query: str) -> Optional[List[Dict[str, Any]]]:
        """
        Search Nominatim API for a given query.
        
        Args:
            query: Search query
        
        Returns:
            List of results or None if no results found
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    self._base_url,
                    params={
                        "q": query,
                        "format": "json",
                        "addressdetails": 1,
                        "limit": 10,
                    },
                    headers={"User-Agent": "SurForecast/1.0"}
                )
                response.raise_for_status()
                results = response.json()
                
                return results if results else None
        
        except httpx.HTTPError as e:
            logger.warning(f"[OSM] HTTP error for query '{query}': {e}")
            return None
        except Exception as e:
            logger.warning(f"[OSM] Unexpected error for query '{query}': {e}")
            return None
    
    def _calculate_name_similarity(self, name1: str, name2: str) -> float:
        """Calculate similarity between two names (0.0 to 1.0)"""
        return SequenceMatcher(None, name1.lower(), name2.lower()).ratio()
    
    def _select_best_match(self, results: List[Dict[str, Any]], original_name: str) -> Dict[str, Any]:
        """
        Select best match from multiple results.
        
        Scoring criteria:
        1. Preferred type (beach > coastline > bay > cove > other) - weight: 0.4
        2. Name similarity to original query - weight: 0.3
        3. OSM importance score - weight: 0.3
        
        Args:
            results: List of OSM results
            original_name: Original beach name query
        
        Returns:
            Best matching result
        """
        if not results:
            raise OSMResolutionError("No results to select from")
        
        if len(results) == 1:
            return results[0]
        
        scored_results = []
        
        for result in results:
            # Type score (0.0 to 1.0)
            result_type = result.get("type", "").lower()
            if result_type in self.PREFERRED_TYPES:
                type_score = (len(self.PREFERRED_TYPES) - self.PREFERRED_TYPES.index(result_type)) / len(self.PREFERRED_TYPES)
            else:
                type_score = 0.0
            
            # Name similarity score (0.0 to 1.0)
            display_name = result.get("display_name", "")
            name_score = self._calculate_name_similarity(original_name, display_name)
            
            # Importance score (0.0 to 1.0, already normalized by OSM)
            importance_score = float(result.get("importance", 0.5))
            
            # Combined score
            total_score = (type_score * 0.4) + (name_score * 0.3) + (importance_score * 0.3)
            
            scored_results.append((total_score, result))
        
        # Sort by score (descending)
        scored_results.sort(key=lambda x: x[0], reverse=True)
        
        best_result = scored_results[0][1]
        logger.debug(
            f"[OSM] Selected best match: {best_result.get('display_name')} "
            f"(score: {scored_results[0][0]:.3f}, type: {best_result.get('type')})"
        )
        
        return best_result
    
    def _get_alternatives(self, results: List[Dict[str, Any]], best_match: Dict[str, Any], max_alternatives: int = 3) -> List[Dict[str, Any]]:
        """
        Get alternative matches (excluding best match).
        
        Args:
            results: All OSM results
            best_match: The selected best match
            max_alternatives: Maximum number of alternatives to return
        
        Returns:
            List of alternative matches with simplified info
        """
        best_osm_id = best_match.get("osm_id")
        
        alternatives = []
        for result in results:
            if result.get("osm_id") != best_osm_id:
                alt = {
                    "name": result.get("display_name", ""),
                    "lat": float(result["lat"]),
                    "lon": float(result["lon"]),
                    "osm_id": result.get("osm_id"),
                    "type": result.get("type", "")
                }
                alternatives.append(alt)
                
                if len(alternatives) >= max_alternatives:
                    break
        
        return alternatives
    
    async def _get_location_details(self, lat: float, lon: float) -> Dict[str, str]:
        """
        Get location details (country, region) from coordinates using reverse geocoding.
        
        Args:
            lat: Latitude
            lon: Longitude
        
        Returns:
            Dictionary with country and region
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    self._reverse_url,
                    params={
                        "lat": lat,
                        "lon": lon,
                        "format": "json",
                        "addressdetails": 1,
                    },
                    headers={"User-Agent": "SurForecast/1.0"}
                )
                response.raise_for_status()
                data = response.json()
                
                address = data.get("address", {})
                country = (
                    address.get("country") or
                    address.get("country_code", "").upper() or
                    "Unknown"
                )
                
                region = (
                    address.get("state") or
                    address.get("region") or
                    address.get("county") or
                    address.get("province") or
                    "Unknown"
                )
                
                return {"country": country, "region": region}
        
        except Exception as e:
            logger.warning(f"[OSM] Could not get location details for ({lat}, {lon}): {e}")
            return {"country": "Unknown", "region": "Unknown"}
    
    async def resolve_beach_name_to_coords(
        self,
        beach_name: str,
        country: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Resolve beach name to coordinates using OpenStreetMap with intelligent matching.
        
        Workflow:
        1. Check cache
        2. Generate name variations
        3. Try each variation until results found
        4. Select best match based on type and similarity
        5. Get location details
        6. Cache and return result with alternatives
        
        Args:
            beach_name: Name of the beach to resolve
            country: Optional country hint for better name variations
        
        Returns:
            Dictionary with:
            {
                "beach_name": str,
                "lat": float,
                "lon": float,
                "country": str,
                "region": str,
                "osm_id": int,
                "osm_type": str,
                "alternatives": List[Dict]
            }
        
        Raises:
            OSMResolutionError: If beach cannot be found in OSM
        
        Example:
            result = await resolver.resolve_beach_name_to_coords("Luz", country="Portugal")
            # Returns: {
            #     "beach_name": "Praia da Luz, Lagos, Algarve, Portugal",
            #     "lat": 37.0869,
            #     "lon": -8.7293,
            #     "country": "Portugal",
            #     "region": "Algarve",
            #     "osm_id": 789012,
            #     "osm_type": "node",
            #     "alternatives": [...]
            # }
        """
        cache_key = f"{beach_name}|{country or ''}"
        
        # Check cache first
        if cache_key in self._cache:
            logger.info(f"[OSM] Cache hit for beach: {beach_name}")
            return self._cache[cache_key]
        
        logger.info(f"[OSM] Resolving beach: {beach_name} (country: {country})")
        
        # Generate name variations
        variations = self._generate_name_variations(beach_name, country)
        logger.debug(f"[OSM] Trying {len(variations)} name variations: {variations}")
        
        # Try each variation until we find results
        all_results = None
        successful_query = None
        
        for variation in variations:
            results = await self._search_nominatim(variation)
            if results:
                all_results = results
                successful_query = variation
                logger.debug(f"[OSM] Found {len(results)} results for '{variation}'")
                break
        
        if not all_results:
            logger.warning(f"[OSM] No results found for any variation of: {beach_name}")
            raise OSMResolutionError(f"Could not resolve beach name: {beach_name}")
        
        # Select best match
        best_match = self._select_best_match(all_results, beach_name)
        
        # Get location details
        lat = float(best_match["lat"])
        lon = float(best_match["lon"])
        location_details = await self._get_location_details(lat, lon)
        
        # Get alternatives
        alternatives = self._get_alternatives(all_results, best_match)
        
        # Extract clean beach name (first part before comma, or from address)
        display_name = best_match.get("display_name", beach_name)
        address = best_match.get("address", {})
        
        # Priority: address.beach > first part of display_name
        clean_beach_name = (
            address.get("beach") or 
            address.get("tourism") or 
            display_name.split(",")[0].strip()
        )
        
        # Build result
        result = {
            "beach_name": clean_beach_name,
            "lat": lat,
            "lon": lon,
            "country": location_details["country"],
            "region": location_details["region"],
            "osm_id": best_match.get("osm_id"),
            "osm_type": best_match.get("osm_type", "unknown"),
            "alternatives": alternatives
        }
        
        # Cache the result
        self._cache[cache_key] = result
        
        logger.info(
            f"[OSM] ✅ Resolved '{beach_name}' → "
            f"{result['beach_name']} ({result['lat']}, {result['lon']}) "
            f"in {result['country']}, {result['region']} "
            f"(+{len(alternatives)} alternatives)"
        )
        
        return result
    
    async def resolve_coords_to_location(self, lat: float, lon: float) -> Dict[str, str]:
        """
        Reverse geocoding: Get location details from coordinates.
        
        Args:
            lat: Latitude
            lon: Longitude
        
        Returns:
            Dictionary with country and region
        
        Example:
            result = await resolver.resolve_coords_to_location(37.0869, -8.7293)
            # Returns: {"country": "Portugal", "region": "Algarve"}
        """
        logger.info(f"[OSM] Reverse geocoding: ({lat}, {lon})")
        return await self._get_location_details(lat, lon)
