import pytest
import httpx
from datetime import datetime, timezone, timedelta
from unittest.mock import Mock, AsyncMock, patch
import os
import uuid

from app.services.forecastService import ForecastService
from app.services.supabase_client import SupabaseClient

# ============================================================================
# SHARED MOCK RESPONSES
# ============================================================================

class MockResponse:
    """Shared mock for httpx.Client.get responses"""
    def __init__(self, data, status_code=200):
        self._data = data
        self.status_code = status_code

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("Error", request=None, response=None)


class MockAsyncResponse:
    """Shared mock for httpx.AsyncClient.get responses"""
    def __init__(self, data, status=200):
        self._data = data
        self.status_code = status

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)


# ============================================================================
# FORECAST TEST DATA
# ============================================================================

def _sample_stormglass_raw():
    """Standard Stormglass-like response for forecast tests"""
    now = datetime.now(timezone.utc)
    return {
    "hours": [
        {
            "time": "2025-10-28T00:00:00+00:00",
            "waveDirection": {
                "ecmwf": 293.14,
                "meteo": 335.6,
                "noaa": 344.87,
                "sg": 293.14
            },
            "waveHeight": {
                "dwd": 0.67,
                "ecmwf": 0.58,
                "meteo": 1.12,
                "noaa": 0.94,
                "sg": 0.58
            },
            "wavePeriod": {
                "ecmwf": 6.39,
                "meteo": 5.62,
                "noaa": 9.02,
                "sg": 6.39
            },
            "windDirection": {
                "dwd": 144.69,
                "ecmwf": 126.11,
                "ecmwf:aifs": 138.29,
                "noaa": 153.57,
                "sg": 126.11
            },
            "windSpeed": {
                "dwd": 1.29,
                "ecmwf": 1.49,
                "ecmwf:aifs": 2.77,
                "noaa": 5.53,
                "sg": 1.49
            }
        },
        {
            "time": "2025-10-28T01:00:00+00:00",
            "waveDirection": {
                "ecmwf": 286.0,
                "meteo": 332.08,
                "noaa": 344.99,
                "sg": 286.0
            },
            "waveHeight": {
                "dwd": 0.68,
                "ecmwf": 0.6,
                "meteo": 1.14,
                "noaa": 0.95,
                "sg": 0.6
            },
            "wavePeriod": {
                "ecmwf": 5.55,
                "meteo": 5.26,
                "noaa": 9.02,
                "sg": 5.55
            },
            "windDirection": {
                "dwd": 125.87,
                "ecmwf": 118.53,
                "ecmwf:aifs": 138.96,
                "noaa": 148.62,
                "sg": 118.53
            },
            "windSpeed": {
                "dwd": 1.27,
                "ecmwf": 1.62,
                "ecmwf:aifs": 3.12,
                "noaa": 5.95,
                "sg": 1.62
            }
        },
        {
            "time": "2025-10-28T02:00:00+00:00",
            "waveDirection": {
                "ecmwf": 278.86,
                "meteo": 328.55,
                "noaa": 345.11,
                "sg": 278.86
            },
            "waveHeight": {
                "dwd": 0.68,
                "ecmwf": 0.62,
                "meteo": 1.16,
                "noaa": 0.96,
                "sg": 0.62
            },
            "wavePeriod": {
                "ecmwf": 4.71,
                "meteo": 4.9,
                "noaa": 9.01,
                "sg": 4.71
            },
            "windDirection": {
                "dwd": 126.38,
                "ecmwf": 110.96,
                "ecmwf:aifs": 139.64,
                "noaa": 143.67,
                "sg": 110.96
            },
            "windSpeed": {
                "dwd": 1.42,
                "ecmwf": 1.76,
                "ecmwf:aifs": 3.47,
                "noaa": 6.38,
                "sg": 1.76
            }
        },
        {
            "time": "2025-10-28T03:00:00+00:00",
            "waveDirection": {
                "ecmwf": 271.72,
                "meteo": 325.03,
                "noaa": 345.23,
                "sg": 271.72
            },
            "waveHeight": {
                "dwd": 0.7,
                "ecmwf": 0.64,
                "meteo": 1.18,
                "noaa": 0.97,
                "sg": 0.64
            },
            "wavePeriod": {
                "ecmwf": 3.87,
                "meteo": 4.54,
                "noaa": 9.01,
                "sg": 3.87
            },
            "windDirection": {
                "dwd": 116.54,
                "ecmwf": 103.38,
                "ecmwf:aifs": 140.31,
                "noaa": 138.72,
                "sg": 103.38
            },
            "windSpeed": {
                "dwd": 1.85,
                "ecmwf": 1.89,
                "ecmwf:aifs": 3.82,
                "noaa": 6.8,
                "sg": 1.89
            }
        },
        {
            "time": "2025-10-28T04:00:00+00:00",
            "waveDirection": {
                "ecmwf": 260.25,
                "meteo": 313.75,
                "noaa": 345.08,
                "sg": 260.25
            },
            "waveHeight": {
                "dwd": 0.73,
                "ecmwf": 0.68,
                "meteo": 1.22,
                "noaa": 1.01,
                "sg": 0.68
            },
            "wavePeriod": {
                "ecmwf": 3.7,
                "meteo": 4.5,
                "noaa": 8.97,
                "sg": 3.7
            },
            "windDirection": {
                "dwd": 122.55,
                "ecmwf": 114.37,
                "ecmwf:aifs": 140.98,
                "noaa": 142.92,
                "sg": 114.37
            },
            "windSpeed": {
                "dwd": 2.2,
                "ecmwf": 2.39,
                "ecmwf:aifs": 4.17,
                "noaa": 7.25,
                "sg": 2.39
            }
        },
        {
            "time": "2025-10-28T05:00:00+00:00",
            "waveDirection": {
                "ecmwf": 248.77,
                "meteo": 302.47,
                "noaa": 344.92,
                "sg": 248.77
            },
            "waveHeight": {
                "dwd": 0.77,
                "ecmwf": 0.72,
                "meteo": 1.26,
                "noaa": 1.06,
                "sg": 0.72
            },
            "wavePeriod": {
                "ecmwf": 3.54,
                "meteo": 4.45,
                "noaa": 8.93,
                "sg": 3.54
            },
            "windDirection": {
                "dwd": 122.98,
                "ecmwf": 125.36,
                "ecmwf:aifs": 141.66,
                "noaa": 147.11,
                "sg": 125.36
            },
            "windSpeed": {
                "dwd": 2.17,
                "ecmwf": 2.88,
                "ecmwf:aifs": 4.52,
                "noaa": 7.69,
                "sg": 2.88
            }
        },
        {
            "time": "2025-10-28T06:00:00+00:00",
            "waveDirection": {
                "ecmwf": 237.3,
                "meteo": 291.19,
                "noaa": 344.77,
                "sg": 237.3
            },
            "waveHeight": {
                "dwd": 0.83,
                "ecmwf": 0.76,
                "meteo": 1.3,
                "noaa": 1.1,
                "sg": 0.76
            },
            "wavePeriod": {
                "ecmwf": 3.37,
                "meteo": 4.41,
                "noaa": 8.89,
                "sg": 3.37
            },
            "windDirection": {
                "dwd": 122.22,
                "ecmwf": 136.35,
                "ecmwf:aifs": 142.33,
                "noaa": 151.31,
                "sg": 136.35
            },
            "windSpeed": {
                "dwd": 2.31,
                "ecmwf": 3.38,
                "ecmwf:aifs": 4.87,
                "noaa": 8.14,
                "sg": 3.38
            }
        },
        {
            "time": "2025-10-28T07:00:00+00:00",
            "waveDirection": {
                "ecmwf": 230.51,
                "meteo": 271.77,
                "noaa": 344.48,
                "sg": 230.51
            },
            "waveHeight": {
                "dwd": 0.9,
                "ecmwf": 0.83,
                "meteo": 1.39,
                "noaa": 1.16,
                "sg": 0.83
            },
            "wavePeriod": {
                "ecmwf": 3.4,
                "meteo": 4.43,
                "noaa": 8.85,
                "sg": 3.4
            },
            "windDirection": {
                "dwd": 113.96,
                "ecmwf": 142.86,
                "ecmwf:aifs": 145.48,
                "noaa": 157.17,
                "sg": 142.86
            },
            "windSpeed": {
                "dwd": 2.63,
                "ecmwf": 3.82,
                "ecmwf:aifs": 5.17,
                "noaa": 8.64,
                "sg": 3.82
            }
        },
        {
            "time": "2025-10-28T08:00:00+00:00",
            "waveDirection": {
                "ecmwf": 223.73,
                "meteo": 252.35,
                "noaa": 344.18,
                "sg": 223.73
            },
            "waveHeight": {
                "dwd": 0.99,
                "ecmwf": 0.9,
                "meteo": 1.47,
                "noaa": 1.22,
                "sg": 0.9
            },
            "wavePeriod": {
                "ecmwf": 3.42,
                "meteo": 4.45,
                "noaa": 8.8,
                "sg": 3.42
            },
            "windDirection": {
                "dwd": 132.95,
                "ecmwf": 149.38,
                "ecmwf:aifs": 148.63,
                "noaa": 163.02,
                "sg": 149.38
            },
            "windSpeed": {
                "dwd": 2.94,
                "ecmwf": 4.26,
                "ecmwf:aifs": 5.47,
                "noaa": 9.13,
                "sg": 4.26
            }
        },
        {
            "time": "2025-10-28T09:00:00+00:00",
            "waveDirection": {
                "ecmwf": 216.95,
                "meteo": 232.93,
                "noaa": 343.89,
                "sg": 216.95
            },
            "waveHeight": {
                "dwd": 1.1,
                "ecmwf": 0.97,
                "meteo": 1.56,
                "noaa": 1.28,
                "sg": 0.97
            },
            "wavePeriod": {
                "ecmwf": 3.45,
                "meteo": 4.47,
                "noaa": 8.76,
                "sg": 3.45
            },
            "windDirection": {
                "dwd": 150.82,
                "ecmwf": 155.89,
                "ecmwf:aifs": 151.79,
                "noaa": 168.88,
                "sg": 155.89
            },
            "windSpeed": {
                "dwd": 3.8,
                "ecmwf": 4.7,
                "ecmwf:aifs": 5.77,
                "noaa": 9.63,
                "sg": 4.7
            }
        },
        {
            "time": "2025-10-28T10:00:00+00:00",
            "waveDirection": {
                "ecmwf": 218.49,
                "meteo": 232.91,
                "noaa": 304.49,
                "sg": 218.49
            },
            "waveHeight": {
                "dwd": 1.24,
                "ecmwf": 1.05,
                "meteo": 1.63,
                "noaa": 1.39,
                "sg": 1.05
            },
            "wavePeriod": {
                "ecmwf": 3.58,
                "meteo": 4.58,
                "noaa": 7.82,
                "sg": 3.58
            },
            "windDirection": {
                "dwd": 166.28,
                "ecmwf": 165.13,
                "ecmwf:aifs": 154.94,
                "noaa": 169.14,
                "sg": 165.13
            },
            "windSpeed": {
                "dwd": 5.1,
                "ecmwf": 5.1,
                "ecmwf:aifs": 6.08,
                "noaa": 9.66,
                "sg": 5.1
            }
        },
        {
            "time": "2025-10-28T11:00:00+00:00",
            "waveDirection": {
                "ecmwf": 220.03,
                "meteo": 232.88,
                "noaa": 265.09,
                "sg": 220.03
            },
            "waveHeight": {
                "dwd": 1.37,
                "ecmwf": 1.12,
                "meteo": 1.69,
                "noaa": 1.49,
                "sg": 1.12
            },
            "wavePeriod": {
                "ecmwf": 3.71,
                "meteo": 4.7,
                "noaa": 6.87,
                "sg": 3.71
            },
            "windDirection": {
                "dwd": 169.06,
                "ecmwf": 174.37,
                "ecmwf:aifs": 158.09,
                "noaa": 169.4,
                "sg": 174.37
            },
            "windSpeed": {
                "dwd": 5.55,
                "ecmwf": 5.49,
                "ecmwf:aifs": 6.38,
                "noaa": 9.69,
                "sg": 5.49
            }
        },
        {
            "time": "2025-10-28T12:00:00+00:00",
            "waveDirection": {
                "ecmwf": 221.58,
                "meteo": 232.86,
                "noaa": 225.69,
                "sg": 221.58
            },
            "waveHeight": {
                "dwd": 1.46,
                "ecmwf": 1.2,
                "meteo": 1.76,
                "noaa": 1.6,
                "sg": 1.2
            },
            "wavePeriod": {
                "ecmwf": 3.83,
                "meteo": 4.81,
                "noaa": 5.93,
                "sg": 3.83
            },
            "windDirection": {
                "dwd": 171.29,
                "ecmwf": 183.61,
                "ecmwf:aifs": 161.24,
                "noaa": 169.66,
                "sg": 183.61
            },
            "windSpeed": {
                "dwd": 5.51,
                "ecmwf": 5.89,
                "ecmwf:aifs": 6.68,
                "noaa": 9.72,
                "sg": 5.89
            }
        },
        {
            "time": "2025-10-28T13:00:00+00:00",
            "waveDirection": {
                "ecmwf": 224.61,
                "meteo": 235.7,
                "noaa": 225.83,
                "sg": 224.61
            },
            "waveHeight": {
                "dwd": 1.52,
                "ecmwf": 1.3,
                "meteo": 1.83,
                "noaa": 1.72,
                "sg": 1.3
            },
            "wavePeriod": {
                "ecmwf": 4.05,
                "meteo": 4.94,
                "noaa": 6.1,
                "sg": 4.05
            },
            "windDirection": {
                "dwd": 178.3,
                "ecmwf": 191.18,
                "ecmwf:aifs": 164.76,
                "noaa": 179.08,
                "sg": 191.18
            },
            "windSpeed": {
                "dwd": 5.9,
                "ecmwf": 5.72,
                "ecmwf:aifs": 6.48,
                "noaa": 10.75,
                "sg": 5.72
            }
        },
        {
            "time": "2025-10-28T14:00:00+00:00",
            "waveDirection": {
                "ecmwf": 227.65,
                "meteo": 238.54,
                "noaa": 225.98,
                "sg": 227.65
            },
            "waveHeight": {
                "dwd": 1.55,
                "ecmwf": 1.39,
                "meteo": 1.91,
                "noaa": 1.84,
                "sg": 1.39
            },
            "wavePeriod": {
                "ecmwf": 4.26,
                "meteo": 5.08,
                "noaa": 6.27,
                "sg": 4.26
            },
            "windDirection": {
                "dwd": 183.12,
                "ecmwf": 198.76,
                "ecmwf:aifs": 168.28,
                "noaa": 188.49,
                "sg": 198.76
            },
            "windSpeed": {
                "dwd": 5.37,
                "ecmwf": 5.55,
                "ecmwf:aifs": 6.27,
                "noaa": 11.78,
                "sg": 5.55
            }
        },
        {
            "time": "2025-10-28T15:00:00+00:00",
            "waveDirection": {
                "ecmwf": 230.68,
                "meteo": 241.38,
                "noaa": 226.12,
                "sg": 230.68
            },
            "waveHeight": {
                "dwd": 1.58,
                "ecmwf": 1.49,
                "meteo": 1.98,
                "noaa": 1.96,
                "sg": 1.49
            },
            "wavePeriod": {
                "ecmwf": 4.48,
                "meteo": 5.21,
                "noaa": 6.44,
                "sg": 4.48
            },
            "windDirection": {
                "dwd": 182.61,
                "ecmwf": 206.33,
                "ecmwf:aifs": 171.81,
                "noaa": 197.91,
                "sg": 206.33
            },
            "windSpeed": {
                "dwd": 5.5,
                "ecmwf": 5.38,
                "ecmwf:aifs": 6.07,
                "noaa": 12.81,
                "sg": 5.38
            }
        },
        {
            "time": "2025-10-28T16:00:00+00:00",
            "waveDirection": {
                "ecmwf": 230.61,
                "meteo": 245.8,
                "noaa": 226.89,
                "sg": 230.61
            },
            "waveHeight": {
                "dwd": 1.62,
                "ecmwf": 1.57,
                "meteo": 1.97,
                "noaa": 1.98,
                "sg": 1.57
            },
            "wavePeriod": {
                "ecmwf": 4.52,
                "meteo": 5.32,
                "noaa": 6.57,
                "sg": 4.52
            },
            "windDirection": {
                "dwd": 185.29,
                "ecmwf": 203.85,
                "ecmwf:aifs": 175.33,
                "noaa": 192.29,
                "sg": 203.85
            },
            "windSpeed": {
                "dwd": 5.68,
                "ecmwf": 5.13,
                "ecmwf:aifs": 5.87,
                "noaa": 11.6,
                "sg": 5.13
            }
        },
        {
            "time": "2025-10-28T17:00:00+00:00",
            "waveDirection": {
                "ecmwf": 230.53,
                "meteo": 250.22,
                "noaa": 227.66,
                "sg": 230.53
            },
            "waveHeight": {
                "dwd": 1.65,
                "ecmwf": 1.64,
                "meteo": 1.96,
                "noaa": 2.01,
                "sg": 1.64
            },
            "wavePeriod": {
                "ecmwf": 4.57,
                "meteo": 5.44,
                "noaa": 6.71,
                "sg": 4.57
            },
            "windDirection": {
                "dwd": 180.43,
                "ecmwf": 201.36,
                "ecmwf:aifs": 178.85,
                "noaa": 186.68,
                "sg": 201.36
            },
            "windSpeed": {
                "dwd": 5.72,
                "ecmwf": 4.89,
                "ecmwf:aifs": 5.66,
                "noaa": 10.39,
                "sg": 4.89
            }
        },
        {
            "time": "2025-10-28T18:00:00+00:00",
            "waveDirection": {
                "ecmwf": 230.46,
                "meteo": 254.64,
                "noaa": 228.43,
                "sg": 230.46
            },
            "waveHeight": {
                "dwd": 1.67,
                "ecmwf": 1.72,
                "meteo": 1.95,
                "noaa": 2.03,
                "sg": 1.72
            },
            "wavePeriod": {
                "ecmwf": 4.61,
                "meteo": 5.55,
                "noaa": 6.84,
                "sg": 4.61
            },
            "windDirection": {
                "dwd": 182.6,
                "ecmwf": 198.88,
                "ecmwf:aifs": 182.37,
                "noaa": 181.06,
                "sg": 198.88
            },
            "windSpeed": {
                "dwd": 5.64,
                "ecmwf": 4.64,
                "ecmwf:aifs": 5.46,
                "noaa": 9.18,
                "sg": 4.64
            }
        },
        {
            "time": "2025-10-28T19:00:00+00:00",
            "waveDirection": {
                "ecmwf": 230.27,
                "meteo": 255.0,
                "noaa": 228.09,
                "sg": 230.27
            },
            "waveHeight": {
                "dwd": 1.66,
                "ecmwf": 1.78,
                "meteo": 1.95,
                "noaa": 2.0,
                "sg": 1.78
            },
            "wavePeriod": {
                "ecmwf": 4.69,
                "meteo": 5.48,
                "noaa": 6.89,
                "sg": 4.69
            },
            "windDirection": {
                "dwd": 181.22,
                "ecmwf": 189.84,
                "ecmwf:aifs": 181.99,
                "noaa": 181.27,
                "sg": 189.84
            },
            "windSpeed": {
                "dwd": 4.82,
                "ecmwf": 4.33,
                "ecmwf:aifs": 5.18,
                "noaa": 9.17,
                "sg": 4.33
            }
        }
    ],
    "meta": {
        "cost": 1,
        "dailyQuota": 10,
        "end": "2025-10-28 19:00",
        "lat": 38.67943,
        "lng": -9.33525,
        "params": [
            "waveHeight",
            "wavePeriod",
            "windSpeed",
            "windDirection",
            "waveDirection"
        ],
        "requestCount": 9,
        "start": "2025-10-28 00:00"
    }
}


# ============================================================================
# GET MOCK FACTORIES (for ForecastService tests)
# ============================================================================

def _default_sync_get_factory():
    """Default sync GET factory for Stormglass requests"""
    def get(self, url, params=None, headers=None, timeout=None):
        return MockResponse(_sample_stormglass_raw())
    return get


def make_sync_get_empty():
    """Factory: empty forecast data"""
    def get(self, url, params=None, headers=None, timeout=None):
        return MockResponse({"hours": []})
    return get


def make_sync_get_error():
    """Factory: HTTP error response"""
    def get(self, url, params=None, headers=None, timeout=None):
        return MockResponse({}, status_code=401)
    return get


# ============================================================================
# SUPABASE TEST DATA & FACTORIES
# ============================================================================

def make_mock_beach(beach_id: int = 1, name: str = None, **overrides) -> dict:
    """
    Factory para criar dados fake de praia.
    
    Args:
        beach_id: ID da praia (padrão: 1)
        name: Nome da praia (padrão: "Praia {beach_id}")
        **overrides: Qualquer campo pode ser sobrescrito
    
    Returns:
        Dicionário com dados de praia
    """
    base = {
        "id": beach_id,
        "name": name or f"Praia {beach_id}",
        "latitude": 38.6 + (beach_id * 0.1),
        "longitude": -9.2 - (beach_id * 0.1),
        "orientation": 90.0 * beach_id,
        "country": "Portugal",
        "region": "Setúbal" if beach_id % 2 == 0 else "Cascais",
        "difficulty_level": "beginner" if beach_id % 2 == 0 else "advanced",
    }
    base.update(overrides)
    return base


def make_mock_forecast(
    beach_id: int = 1,
    forecast_id: int = 1,
    wave_height: float = 1.5,
    **overrides
) -> dict:
    """
    Factory para criar dados fake de previsão.
    
    Args:
        beach_id: ID da praia (padrão: 1)
        forecast_id: ID da previsão (padrão: 1)
        wave_height: Altura da onda (padrão: 1.5)
        **overrides: Qualquer campo pode ser sobrescrito
    
    Returns:
        Dicionário com dados de previsão
    """
    base = {
        "id": forecast_id,
        "beach_id": beach_id,
        "wave_height": wave_height,
        "wave_period": 8.0 + (forecast_id * 0.5),
        "wind_speed": 15.0 + (forecast_id * 2),
        "wind_direction": 270.0,
        "condition": "good" if wave_height < 2.0 else "excellent",
        "forecast_time": datetime.now(timezone.utc).isoformat(),
    }
    base.update(overrides)
    return base


def make_mock_user(user_id: str = None, email: str = None, **overrides) -> dict:
    """
    Factory para criar dados fake de usuário.
    
    Args:
        user_id: ID do usuário (padrão: uuid aleatório)
        email: Email do usuário (padrão: "test@example.com")
        **overrides: Qualquer campo pode ser sobrescrito
    
    Returns:
        Dicionário com dados de usuário
    """
    uid = user_id or str(uuid.uuid4())
    base = {
        "id": uid,
        "email": email or "test@example.com",
        "username": "testuser",
        "full_name": "Test User",
        "role": "user",
        "is_active": True,
    }
    base.update(overrides)
    return base


def make_mock_user_preferences(
    user_id: str = None,
    pref_id: str = None,
    **overrides
) -> dict:
    """
    Factory para criar dados fake de preferências de usuário.
    
    Args:
        user_id: ID do usuário (padrão: uuid aleatório)
        pref_id: ID das preferências (padrão: uuid aleatório)
        **overrides: Qualquer campo pode ser sobrescrito
    
    Returns:
        Dicionário com dados de preferências
    """
    base = {
        "id": pref_id or str(uuid.uuid4()),
        "user_id": user_id or str(uuid.uuid4()),
        "favorite_beaches": ["1", "2"],
        "preferred_conditions": ["good", "excellent"],
        "notification_frequency": "daily",
        "email_notifications": True,
    }
    base.update(overrides)
    return base


class MockSupabaseProvider:
    """
    Provedor de dados fake para SupabaseClient em modo mock.
    
    Este é um exemplo de mock_provider que pode ser passado para SupabaseClient.
    Implementa a interface necessária: get_beaches(), get_beach(), etc.
    
    Uso:
        provider = MockSupabaseProvider()
        client = SupabaseClient(use_mock=True, mock_provider=provider)
        beaches = await client.get_beaches()  # Retorna dados fake
    """
    
    def __init__(self, beaches: list = None, forecasts: list = None, users: dict = None):
        """
        Inicializa o provedor mock.
        
        Args:
            beaches: Lista de praias fake (padrão: cria 2 praias)
            forecasts: Lista de previsões fake (padrão: cria 2 previsões)
            users: Dict {user_id: user_data} (padrão: vazio)
        """
        if beaches is None:
            beaches = [
                make_mock_beach(beach_id=1, name="Praia da Costa da Caparica"),
                make_mock_beach(beach_id=2, name="Praia de Guincho"),
            ]
        if forecasts is None:
            forecasts = [
                make_mock_forecast(beach_id=1, forecast_id=1),
                make_mock_forecast(beach_id=2, forecast_id=2),
            ]
        
        self.beaches = beaches
        self.forecasts = forecasts
        self.users = users or {}
        self.preferences = {}
    
    def get_beaches(self) -> list:
        """Retorna todas as praias"""
        return self.beaches
    
    def get_beach(self, beach_id: int) -> dict:
        """Retorna uma praia específica"""
        return next((b for b in self.beaches if b["id"] == beach_id), None)
    
    def get_beach_by_coordinates(self, lat: float, lon: float) -> dict:
        """Retorna praia por coordenadas"""
        return next(
            (b for b in self.beaches if b["latitude"] == lat and b["longitude"] == lon),
            None
        )
    
    def get_beach_by_name(self, name: str) -> dict:
        """Retorna praia por nome"""
        return next((b for b in self.beaches if b.get("name") == name), None)
    
    def get_forecasts(self, beach_id: int = None) -> list:
        """Retorna previsões, opcionalmente filtradas por beach_id"""
        if beach_id is None:
            return self.forecasts
        return [f for f in self.forecasts if f["beach_id"] == beach_id]
    
    def get_user(self, user_id: str) -> dict:
        """Retorna um usuário"""
        return self.users.get(user_id, make_mock_user(user_id=user_id))
    
    def get_user_preferences(self, user_id: str) -> dict:
        """Retorna preferências de um usuário"""
        return self.preferences.get(user_id, make_mock_user_preferences(user_id=user_id))
    
    def add_beach(self, beach: dict):
        """Adiciona uma praia ao provedor"""
        self.beaches.append(beach)
    
    def add_forecast(self, forecast: dict):
        """Adiciona uma previsão ao provedor"""
        self.forecasts.append(forecast)
    
    def add_user(self, user: dict):
        """Adiciona um usuário ao provedor"""
        self.users[user["id"]] = user
    
    def set_user_preferences(self, user_id: str, prefs: dict):
        """Define preferências para um usuário"""
        self.preferences[user_id] = prefs


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def forecast_service():
    """
    Provides a ForecastService instance pre-initialized with common test parameters.
    Use this for tests that don't need custom initialization.
    """
    return ForecastService(
        lat=38.67943,
        lon=-9.33525,
        start=datetime(2025, 10, 28, 0, 0, 0, tzinfo=timezone.utc),
        end=datetime(2025, 10, 28, 19, 0, 0, tzinfo=timezone.utc),
        beach_facing_azimuth=203.24,
    )





@pytest.fixture
def patch_httpx_sync_get(monkeypatch):
    """
    Mock for httpx.Client.get (ForecastService tests).
    Use in tests that need to mock sync HTTP calls.
    """
    def _patcher(factory):
        monkeypatch.setattr(httpx.Client, "get", factory())
    return _patcher


# ============================================================================
# SUPABASE CLIENT FIXTURES
# ============================================================================

@pytest.fixture
def mock_supabase_client():
    """
    Provides a mocked SupabaseClient for testing without connecting to Supabase.
    All database operations return mock data.
    """
    client = Mock(spec=SupabaseClient)
    
    # Mock methods for beaches
    client.get_beaches = AsyncMock(return_value=[
        make_mock_beach(beach_id=1, name="Costa da Caparica"),
    ])
    
    # Mock methods for forecasts
    client.get_forecasts = AsyncMock(return_value=[
        make_mock_forecast(beach_id=1, forecast_id=1),
    ])
    
    # Mock methods for users
    client.get_user = AsyncMock(return_value=make_mock_user())
    
    # Mock methods for preferences
    client.get_user_preferences = AsyncMock(
        return_value=make_mock_user_preferences()
    )
    
    return client


@pytest.fixture
def supabase_client_with_mock_provider():
    """
    Provides a real SupabaseClient instance configured in mock mode.
    Uses a MockSupabaseProvider to generate test data.
    
    Uso:
        client = supabase_client_with_mock_provider
        beaches = await client.get_beaches()
    """
    provider = MockSupabaseProvider()
    client = SupabaseClient(
        url="https://mock.supabase.co",
        key="mock_key",
        use_mock=True,
        mock_provider=provider,
    )
    return client


@pytest.fixture
def mock_supabase_provider():
    """
    Provides a MockSupabaseProvider that can be customized and passed to SupabaseClient.
    
    Uso:
        provider = mock_supabase_provider
        provider.add_beach(make_mock_beach(beach_id=3, name="Custom Beach"))
        client = SupabaseClient(use_mock=True, mock_provider=provider)
    """
    return MockSupabaseProvider()


# ============================================================================
# SHARED TEST DATA EXPORTS
# ============================================================================

# Make test data accessible to test modules
SAMPLE_STORMGLASS_RAW = _sample_stormglass_raw()

# ============================================================================
# AUTHENTICATION FIXTURES
# ============================================================================

import jwt
import time


def create_jwt_token(
    user_id: str = "550e8400-e29b-41d4-a716-446655440000",
    email: str = "test@example.com",
    secret: str = "test-secret-key",
    expired: bool = False,
) -> str:
    """
    Helper to create JWT tokens for testing.
    
    Args:
        user_id: User UUID
        email: User email
        secret: JWT secret key
        expired: If True, token is already expired
    
    Returns:
        Encoded JWT token
    """
    now = time.time()
    
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(now),
        "exp": int(now) + (3600 if not expired else -3600),
    }
    
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token


@pytest.fixture
def valid_jwt_token():
    """Valid JWT token for testing authentication"""
    return create_jwt_token()


@pytest.fixture
def expired_jwt_token():
    """Expired JWT token"""
    return create_jwt_token(expired=True)


@pytest.fixture
def auth_headers(valid_jwt_token):
    """Authorization headers with valid token"""
    return {"Authorization": f"Bearer {valid_jwt_token}"}


@pytest.fixture
def invalid_auth_headers():
    """Authorization headers with invalid token"""
    return {"Authorization": "Bearer invalid.token.here"}


# ============================================================================
# SAVED FORECASTS FIXTURES
# ============================================================================

def make_saved_forecast(
    forecast_id: str = "12345",
    user_id: str = "550e8400-e29b-41d4-a716-446655440000",
    beach_id: str = "carcavelos",
    beach_name: str = "Carcavelos",
    **overrides
) -> dict:
    """
    Factory para criar dados fake de previsão salva.
    
    Args:
        forecast_id: ID da previsão salva
        user_id: ID do usuário
        beach_id: ID da praia
        beach_name: Nome da praia
        **overrides: Qualquer campo pode ser sobrescrito
    
    Returns:
        Dicionário com dados de previsão salva
    """
    base = {
        "id": forecast_id,
        "user_id": user_id,
        "beach_id": beach_id,
        "beach_name": beach_name,
        "wave_height": 1.5,
        "wind_speed": 15,
        "temperature": 18,
        "forecast_date": "2025-11-05T10:00:00Z",
        "created_at": "2025-11-05T10:05:00Z",
    }
    base.update(overrides)
    return base


@pytest.fixture
def saved_forecast_data():
    """Sample saved forecast request data"""
    return {
        "beach_id": "carcavelos",
        "beach_name": "Carcavelos",
        "wave_height": 1.5,
        "wind_speed": 15,
        "temperature": 18,
        "forecast_date": "2025-11-05T10:00:00Z",
    }


@pytest.fixture
def saved_forecast_response():
    """Sample saved forecast response"""
    return make_saved_forecast()


# ============================================================================
# USER PROFILE FIXTURES
# ============================================================================

def make_user_profile(
    user_id: str = "550e8400-e29b-41d4-a716-446655440000",
    email: str = "test@example.com",
    **overrides
) -> dict:
    """
    Factory para criar dados fake de perfil de usuário.
    
    Args:
        user_id: ID do usuário
        email: Email do usuário
        **overrides: Qualquer campo pode ser sobrescrito
    
    Returns:
        Dicionário com dados de perfil
    """
    base = {
        "id": user_id,
        "email": email,
        "username": "testuser",
        "created_at": "2025-11-05T10:00:00Z",
        "preferences": {
            "skill_level": "intermediate",
            "wind_preference": "non-windy",
            "wave_height_min": 1.0,
            "wave_height_max": 2.5,
            "preferred_region": "Lisbon, Portugal",
        }
    }
    base.update(overrides)
    return base


@pytest.fixture
def user_profile_response():
    """Sample user profile response"""
    return make_user_profile()


@pytest.fixture
def user_usage_response():
    """Sample user usage statistics response"""
    return {
        "chat_messages": 0,
        "saved_beaches": 0,
        "requests_used": 0,
        "requests_limit": 500,
    }


