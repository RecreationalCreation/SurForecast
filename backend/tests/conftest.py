import pytest
import httpx
from datetime import datetime, timezone, timedelta

from app.services.forecastService import ForecastService

# ============================================================================
# SHARED MOCK RESPONSES
# ============================================================================

class MockResponse:
    """Shared mock for httpx.post responses"""
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        return None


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
    return {
        "hours": [
            {
                "time": (datetime.now(timezone.utc)).isoformat(),
                "swellHeight": {"noaa": 1.2},
                "swellPeriod": {"noaa": 9.0},
                "swellDirection": {"noaa": 200.0},
                "windSpeed": {"noaa": 3.0},
                "windDirection": {"noaa": 180.0},
            },
            {
                "time": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(),
                "swellHeight": {"noaa": 0.3},
                "swellPeriod": {"noaa": 5.0},
                "swellDirection": {"noaa": 90.0},
                "windSpeed": {"noaa": 8.0},
                "windDirection": {"noaa": 90.0},
            },
        ]
    }


# ============================================================================
# GET MOCK FACTORIES (for ForecastService tests)
# ============================================================================

def _default_async_get_factory():
    """Default async GET factory for Stormglass requests"""
    async def get(self, url, params=None, headers=None, timeout=None):
        return MockAsyncResponse(_sample_stormglass_raw())
    return get


def make_async_get_empty():
    """Factory: empty forecast data"""
    async def get(self, url, params=None, headers=None, timeout=None):
        return MockAsyncResponse({"hours": []})
    return get


def make_async_get_error():
    """Factory: HTTP error response"""
    async def get(self, url, params=None, headers=None, timeout=None):
        return MockAsyncResponse({}, status=401)
    return get


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def forecast_service():
    """Provides a ForecastService instance for tests"""
    return ForecastService()


@pytest.fixture
def patch_httpx_async_get(monkeypatch):
    """
    Mock for httpx.AsyncClient.get (ForecastService tests).
    Use in tests that need to mock async HTTP calls.
    """
    def _patcher(factory):
        monkeypatch.setattr(httpx.AsyncClient, "get", factory())
    return _patcher


# ============================================================================
# SHARED TEST DATA EXPORTS
# ============================================================================

# Make test data accessible to test modules
SAMPLE_STORMGLASS_RAW = _sample_stormglass_raw()