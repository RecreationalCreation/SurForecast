"""
Forecast service: async fetch, normalization, and neutral categorization.
Uses a tiny in-process TTL cache for the raw HTTP responses.

This service provides neutral, descriptive data without subjective judgments about 
wave quality. It categorizes conditions objectively for later interpretation by LLMs or other modules.
"""
from __future__ import annotations
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple

import httpx

from app.config import get_settings
from app.schemas.forecastSchema import ForecastPoint, ForecastResponse, ForecastRequest

logger = logging.getLogger(__name__)


class ForecastService:
    """
    Encapsulates Stormglass API interaction, data normalization, and neutral categorization.
    
    Design: Initialize with location and temporal parameters, then call generate()
    to produce a complete ForecastResponse object.
    
    Usage:
        svc = ForecastService(
            lat=40.5,
            lon=-8.7,
            start=datetime(...),
            end=datetime(...),
            beach_facing_azimuth=90.0
        )
        response = svc.generate()  # Returns ForecastResponse
        
        # Or override specific parameters:
        response = svc.generate(include_debug=True)
    """
    
    def __init__(
        self,
        lat: float,
        lon: float,
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        beach_facing_azimuth: Optional[float] = None,
        params: str = "waveHeight,wavePeriod,windSpeed,windDirection,waveDirection",
        timeout: Optional[int] = None,
    ):
        """
        Initialize ForecastService with location and temporal parameters.
        
        Args:
            lat: Latitude in decimal degrees
            lon: Longitude in decimal degrees
            start: Start time (UTC) for forecast. Defaults to now.
            end: End time (UTC) for forecast. Defaults to now + 48 hours.
            beach_facing_azimuth: Beach orientation azimuth in degrees (0-360).
                                 If None, angles won't be calculated.
            params: Comma-separated Stormglass parameters to fetch.
            timeout: HTTP timeout in seconds. Uses settings default if None.
        """
        self.settings = get_settings()
        
        # Location parameters
        self.lat = lat
        self.lon = lon
        self.beach_facing_azimuth = beach_facing_azimuth
        
        # Temporal parameters (default to now..now+48h if not provided)
        now = datetime.now(timezone.utc)
        self.start = start or now
        self.end = end or (now + timedelta(hours=48))
        
        # API parameters
        self.params = params
        self.timeout = timeout or self.settings.stormglass_timeout
        self.stormglass_url = self.settings.stormglass_url
        self.stormglass_key = self.settings.stormglass_key

    def generate(
        self,
        include_debug: bool = False,
    ) -> ForecastResponse:
        """
        Main orchestration method: fetch → normalize → categorize → return ForecastResponse.
        
        This is the primary entry point after initialization. It fetches data from Stormglass,
        normalizes it, applies categorization, and returns a complete ForecastResponse object.
        
        Args:
            include_debug: If True, includes debug information in the response.
            
        Returns:
            ForecastResponse containing all forecast points with categorized conditions.
            
        Raises:
            httpx.RequestError: If the API request fails.
        """
        logger.info(f"Generating forecast for ({self.lat}, {self.lon}) from {self.start} to {self.end}")
        
        # Step 1: Fetch raw data from Stormglass
        try:
            raw_data = self.fetch_raw(
                lat=self.lat,
                lon=self.lon,
                start=self.start,
                end=self.end,
                params=self.params
            )
        except Exception as e:
            logger.error(f"Failed to fetch forecast data: {e}")
            raise
        
        # Step 2: Normalize to ForecastPoint objects
        points = self.normalize(raw_data)
        logger.info(f"Normalized {len(points)} forecast points")
        print(f"Normalized {len(points)} forecast points")
        
        # Step 3: Categorize conditions for each point
        categorized_points = [
            self.categorize_conditions(p, self.beach_facing_azimuth)
            for p in points
        ]
        
        # Step 4: Build metadata
        metadata = {
            "location": {"lat": self.lat, "lon": self.lon},
            "period": {
                "start": self.start.isoformat(),
                "end": self.end.isoformat(),
            },
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "beach_facing_azimuth": self.beach_facing_azimuth,
        }
        
        # Step 5: Optional debug info
        debug_info = None
        if include_debug:
            debug_info = {
                "raw_points_count": len(raw_data.get("hours", [])),
                "normalized_points": len(points),
                "categorized_points": len(categorized_points),
                "request_params": self.params,
            }
        
        # Step 6: Create and return ForecastResponse
        response = ForecastResponse(
            lat=self.lat,
            lon=self.lon,
            points=categorized_points,
            metadata=metadata,
            debug=debug_info,
        )
        
        logger.info(f"Successfully generated ForecastResponse with {len(response.points)} points")
        return response

    def fetch_raw(
        self,
        lat: float,
        lon: float,
        start: datetime,
        end: datetime,
        params: str = "waveHeight,wavePeriod,windSpeed,windDirection,waveDirection",
    ) -> Dict[str, Any]:
        """
        Synchronous fetch to Stormglass v2 API.
        
        Args:
            lat: Latitude
            lon: Longitude
            start: Start datetime (UTC)
            end: End datetime (UTC)
            params: Comma-separated parameter names
            
        Returns:
            Raw JSON response from Stormglass API
        """
        headers = {}
        if self.stormglass_key:
            headers["Authorization"] = self.stormglass_key

        query = {
            "lat": lat,
            "lng": lon,
            "params": params,
            "start": start.replace(tzinfo=timezone.utc).isoformat(),
            "end": end.replace(tzinfo=timezone.utc).isoformat(),
        }

        with httpx.Client(timeout=float(self.timeout)) as client:
            resp = client.get(self.stormglass_url, params=query, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            logger.debug(f"Fetched raw forecast data: {len(data.get('hours', []))} hours")
            return data

    @staticmethod
    def _pick_source_value(val: Any) -> Optional[float]:
        """
        Stormglass v2 fields often contain a mapping of sources -> {source: value}.
        Prefer 'noaa' then 'meteo' then 'sg', else pick first numeric.
        """
        if val is None:
            return None
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, dict):
            for preferred in ("noaa", "meteo", "sg"):
                v = val.get(preferred)
                if isinstance(v, (int, float)):
                    return float(v)
            for v in val.values():
                if isinstance(v, (int, float)):
                    return float(v)
        return None

    def normalize(self, raw: Dict[str, Any]) -> List[ForecastPoint]:
        """
        Convert Stormglass raw JSON into ForecastPoint list (hourly entries).
        Picks preferred source value (noaa > meteo > sg > others) for each parameter.
        """
        points: List[ForecastPoint] = []
        entries = raw.get("hours") or raw.get("data") or raw.get("hoursForecast") or raw.get("hours", [])
        if isinstance(entries, dict) and "hours" in entries:
            entries = entries["hours"]

        for e in entries:
            t = e.get("time") or e.get("timestamp")
            if not t:
                continue
            try:
                time = datetime.fromisoformat(t.replace("Z", "+00:00"))
            except Exception:
                continue
            
            fp = ForecastPoint(
                time=time,
                waveHeight=self._pick_source_value(e.get("waveHeight")),
                wavePeriod=self._pick_source_value(e.get("wavePeriod")),
                waveDirection=self._pick_source_value(e.get("waveDirection")),
                windSpeed=self._pick_source_value(e.get("windSpeed")),
                windDirection=self._pick_source_value(e.get("windDirection")),
            )
            points.append(fp)
        return points

    def categorize_conditions(
        self,
        fp: ForecastPoint,
        beach_facing_azimuth: Optional[float] = None,
    ) -> ForecastPoint:
        """
        Backward compatibility wrapper. Categorization is now AI layer responsibility.
        Simply returns the ForecastPoint unchanged.
        """
        return fp