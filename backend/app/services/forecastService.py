"""
Forecast service: async fetch, normalization, deterministic scoring,
and "best windows" extraction. Uses a tiny in-process TTL cache for the raw HTTP responses.

Reads defaults from app.config.get_settings() so scoring weights and TTL are configurable.
"""
from __future__ import annotations
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Any, Optional, Tuple

import httpx
from pydantic import BaseModel

from app.config import get_settings
from app.schemas.forecastSchema import ForecastPoint

logger = logging.getLogger(__name__)


class ForecastService:
    """
    Encapsulates Stormglass API interaction, data normalization, scoring, and window detection.
    
    Usage:
        svc = ForecastService()
        raw = await svc.fetch_raw(lat, lon, start, end)
        points = svc.normalize(raw)
        points = [svc.score_point(p, beach_azimuth) for p in points]
        windows = svc.compute_best_windows(points)
    """
    
    def __init__(self):
        settings = get_settings()
        self.stormglass_url = settings.stormglass_url
        self.stormglass_key = settings.stormglass_key
        self.raw_cache_ttl = settings.raw_cache_ttl
        self.score_weight_height = settings.score_weight_height
        self.score_weight_period = settings.score_weight_period
        self.score_weight_wind = settings.score_weight_wind
        self.score_weight_dir = settings.score_weight_dir
        self.best_min_score = settings.best_min_score
        self.best_min_hours = settings.best_min_hours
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

    def score_point(
        self,
        fp: ForecastPoint,
        beach_facing_azimuth: Optional[float],
        weights: Optional[Dict[str, float]] = None,
    ) -> ForecastPoint:
        """
        Deterministic scoring. Uses instance defaults if weights is None.
        """
        if weights is None:
            weights = {
                "height": self.score_weight_height,
                "period": self.score_weight_period,
                "wind": self.score_weight_wind,
                "dir": self.score_weight_dir,
            }

        h = fp.swellHeight or 0.0
        p = fp.swellPeriod or 0.0
        ws = fp.windSpeed or 0.0
        sd = fp.swellDirection
        az = beach_facing_azimuth

        # height normalization: 0..3m mapped to 0..1
        height_norm = max(0.0, min(1.0, h / 3.0))

        # period normalization: 5..20s -> 0..1
        period_norm = 0.0
        if p > 5.0:
            period_norm = max(0.0, min(1.0, (p - 5.0) / 15.0))

        # wind normalization (0..15 m/s)
        wind_norm = max(0.0, min(1.0, ws / 15.0))

        # direction fit (0..1 where 0 => onshore (bad), 1 => side/offshore (good))
        dir_score = 0.5
        if sd is not None and az is not None:
            diff = self._angle_diff(sd, az)
            dir_score = max(0.0, min(1.0, diff / 90.0))
            if dir_score > 1.0:
                dir_score = 1.0

        comp_height = weights["height"] * height_norm
        comp_period = weights["period"] * period_norm
        comp_dir = weights["dir"] * dir_score
        comp_wind = -weights["wind"] * wind_norm

        raw_score = comp_height + comp_period + comp_dir + comp_wind
        raw_score = max(0.0, min(1.0, raw_score))
        final = int(round(raw_score * 100))

        fp.score = final
        fp.score_breakdown = {
            "height_norm": round(height_norm, 3),
            "period_norm": round(period_norm, 3),
            "dir_score": round(dir_score, 3),
            "wind_norm": round(wind_norm, 3),
            "weighted": {
                "height": round(comp_height, 3),
                "period": round(comp_period, 3),
                "dir": round(comp_dir, 3),
                "wind": round(comp_wind, 3),
            },
            "raw_score": round(raw_score, 3),
        }
        return fp

    def compute_best_windows(
        self,
        points: List[ForecastPoint],
        min_score: Optional[int] = None,
        min_hours: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Find contiguous windows with score >= min_score and length >= min_hours.
        If min_score/min_hours are None, use instance defaults.
        """
        if min_score is None:
            min_score = self.best_min_score
        if min_hours is None:
            min_hours = self.best_min_hours

        windows: List[List[ForecastPoint]] = []
        current: List[ForecastPoint] = []
        for p in points:
            if p.score is not None and p.score >= min_score:
                current.append(p)
            else:
                if len(current) >= min_hours:
                    windows.append(current)
                current = []
        if len(current) >= min_hours:
            windows.append(current)

        out = []
        for win in windows:
            out.append({
                "start": win[0].time,
                "end": win[-1].time + timedelta(hours=1),
                "avg_score": int(round(sum(p.score for p in win) / len(win))),
                "hours": len(win),
            })
        return out