"""
Forecast service: async fetch, normalization, and neutral categorization.
Uses a tiny in-process TTL cache for the raw HTTP responses.

This service provides neutral, descriptive data without subjective judgments about 
wave quality. It categorizes conditions objectively for later interpretation by LLMs or other modules.
"""
from __future__ import annotations
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple

import httpx

from app.config import get_settings
from app.schemas.forecastSchema import ForecastPoint

logger = logging.getLogger(__name__)


class ForecastService:
    """
    Encapsulates Stormglass API interaction, data normalization, and neutral categorization.
    
    Usage:
        svc = ForecastService()
        raw = await svc.fetch_raw(lat, lon, start, end)
        points = svc.normalize(raw)
        points = [svc.categorize_conditions(p, beach_azimuth) for p in points]
    """
    
    def __init__(self):
        settings = get_settings()
        self.stormglass_url = settings.stormglass_url
        self.stormglass_key = settings.stormglass_key
        self.raw_cache_ttl = settings.raw_cache_ttl
        
        # Store settings reference for categorization
        self.settings = settings
        
        # Lightweight in-memory TTL cache for raw responses
        self._raw_cache: Dict[str, Tuple[datetime, Dict[str, Any]]] = {}
        self._cache_lock = asyncio.Lock()

    def _cache_key(self, lat: float, lon: float, start: datetime, end: datetime, params: str) -> str:
        return f"{round(lat, 4)}:{round(lon, 4)}:{start.isoformat()}:{end.isoformat()}:{params}"

    async def _cache_get(self, key: str) -> Optional[Dict[str, Any]]:
        async with self._cache_lock:
            entry = self._raw_cache.get(key)
            if not entry:
                return None
            ts, data = entry
            if datetime.now(timezone.utc) - ts > timedelta(seconds=self.raw_cache_ttl):
                self._raw_cache.pop(key, None)
                return None
            return data

    async def _cache_set(self, key: str, data: Dict[str, Any]) -> None:
        async with self._cache_lock:
            self._raw_cache[key] = (datetime.now(timezone.utc), data)

    async def fetch_raw(
        self,
        lat: float,
        lon: float,
        start: datetime,
        end: datetime,
        params: str = "swellHeight,swellPeriod,swellDirection,windSpeed,windDirection",
    ) -> Dict[str, Any]:
        """
        Async fetch to Stormglass v2. Uses in-memory cache to reduce requests.
        """
        key = self._cache_key(lat, lon, start, end, params)
        cached = await self._cache_get(key)
        if cached is not None:
            logger.debug("Forecast cache hit %s", key)
            return cached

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

        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(self.stormglass_url, params=query, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            await self._cache_set(key, data)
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
                swellHeight=self._pick_source_value(e.get("swellHeight")),
                swellPeriod=self._pick_source_value(e.get("swellPeriod")),
                swellDirection=self._pick_source_value(e.get("swellDirection")),
                windSpeed=self._pick_source_value(e.get("windSpeed")),
                windDirection=self._pick_source_value(e.get("windDirection")),
            )
            points.append(fp)
        return points

    @staticmethod
    def _angle_diff(a: float, b: float) -> float:
        """Return minimal absolute angle difference in degrees (0..180)."""
        return abs((a - b + 180) % 360 - 180)

    def categorize_swell_height(self, height: Optional[float]) -> Optional[str]:
        """
        Categorize swell height into objective ranges using config thresholds.
        """
        if height is None:
            return None
        
        labels = self.settings.swell_height_label_list
        
        if height <= self.settings.swell_height_very_small_max:
            return labels[0]  # "very small"
        elif height <= self.settings.swell_height_small_max:
            return labels[1]  # "small"
        elif height <= self.settings.swell_height_medium_max:
            return labels[2]  # "medium"
        elif height <= self.settings.swell_height_large_max:
            return labels[3]  # "large"
        else:
            return labels[4]  # "very large"

    def categorize_swell_period(self, period: Optional[float]) -> Optional[str]:
        """
        Categorize swell period into objective ranges using config thresholds.
        """
        if period is None:
            return None
        
        labels = self.settings.swell_period_label_list
        
        if period <= self.settings.swell_period_short_max:
            return labels[0]  # "short"
        elif period <= self.settings.swell_period_medium_max:
            return labels[1]  # "medium"
        else:
            return labels[2]  # "long"

    def categorize_wind_speed(self, wind_speed: Optional[float]) -> Optional[str]:
        """
        Categorize wind speed into objective ranges using config thresholds.
        """
        if wind_speed is None:
            return None
        
        labels = self.settings.wind_speed_label_list
        
        if wind_speed <= self.settings.wind_speed_weak_max:
            return labels[0]  # "weak"
        elif wind_speed <= self.settings.wind_speed_moderate_max:
            return labels[1]  # "moderate"
        else:
            return labels[2]  # "strong"

    def calculate_angles(
        self, 
        swell_direction: Optional[float], 
        wind_direction: Optional[float], 
        beach_facing_azimuth: Optional[float]
    ) -> Optional[Dict[str, Any]]:
        """
        Calculate angular relationships between swell/wind and beach orientation using config thresholds.
        """
        if beach_facing_azimuth is None:
            return None

        angles = {}

        # Swell to beach relationship
        if swell_direction is not None:
            swell_to_beach = self._angle_diff(swell_direction, beach_facing_azimuth)
            angles["swell_to_beach"] = round(swell_to_beach, 1)
            
            # Classify swell alignment using config thresholds
            swell_labels = self.settings.swell_alignment_label_list
            
            if swell_to_beach <= self.settings.swell_frontal_max:
                swell_alignment = swell_labels[0]  # "frontal"
            elif swell_to_beach <= self.settings.swell_diagonal_max:
                swell_alignment = swell_labels[1]  # "diagonal"
            elif swell_to_beach <= self.settings.swell_lateral_max:
                swell_alignment = swell_labels[2]  # "lateral"
            else:
                swell_alignment = swell_labels[3]  # "offshore"
            
            angles["swell_alignment"] = swell_alignment

        # Wind to beach relationship
        if wind_direction is not None:
            wind_to_beach = self._angle_diff(wind_direction, beach_facing_azimuth)
            angles["wind_to_beach"] = round(wind_to_beach, 1)
            
            # Classify wind alignment using config thresholds
            wind_labels = self.settings.wind_alignment_label_list
            
            if wind_to_beach <= self.settings.wind_onshore_max:
                wind_alignment = wind_labels[0]  # "onshore"
            elif wind_to_beach <= self.settings.wind_side_onshore_max:
                wind_alignment = wind_labels[1]  # "side-onshore"
            elif wind_to_beach <= self.settings.wind_side_offshore_max:
                wind_alignment = wind_labels[2]  # "side-offshore"
            else:
                wind_alignment = wind_labels[3]  # "offshore"
            
            angles["wind_alignment"] = wind_alignment

        return angles if angles else None

    def categorize_conditions(
        self,
        fp: ForecastPoint,
        beach_facing_azimuth: Optional[float] = None,
    ) -> ForecastPoint:
        """
        Add objective categorization to a ForecastPoint without subjective scoring.
        Uses configurable thresholds from settings.
        """
        # Add semantic categories
        fp.swellHeightCategory = self.categorize_swell_height(fp.swellHeight)
        fp.swellPeriodCategory = self.categorize_swell_period(fp.swellPeriod)
        fp.windSpeedCategory = self.categorize_wind_speed(fp.windSpeed)
        
        # Add angular relationships
        fp.angles = self.calculate_angles(
            fp.swellDirection, 
            fp.windDirection, 
            beach_facing_azimuth
        )
        
        return fp