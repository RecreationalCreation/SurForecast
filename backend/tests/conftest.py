import pytest
import httpx
from datetime import datetime, timezone, timedelta

from app.services.forecastService import ForecastService
from app.services.beachOrientationService import BeachOrientation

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
# BEACH ORIENTATION TEST DATA
# ============================================================================

def _coastline_geom():
    """Standard coastline geometry for beach orientation tests"""
    return {
        "elements": [
            {
                "type": "way",
                "geometry": [
                    {"lat": 33.999, "lon": -118.001},
                    {"lat": 34.001, "lon": -117.999},
                ],
            }
        ]
    }


def _empty_elems():
    """Empty elements response"""
    return {"elements": []}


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
# POST MOCK FACTORIES (for BeachOrientation tests)
# ============================================================================

def _default_post_factory():
    """Default POST factory: alternates water detection responses"""
    state = {"n": 0}

    def post(*args, **kwargs):
        state["n"] += 1
        data = kwargs.get("data") or (args[1] if len(args) > 1 else "")
        q = ""
        if isinstance(data, dict):
            q = data.get("data", "")
        elif isinstance(data, str):
            q = data

        # coastline query
        if "natural=coastline" in q:
            return MockResponse(_coastline_geom())

        # water-like queries: alternate non-empty / empty
        if "natural=water" in q or "way[water]" in q or "waterway" in q or "way[waterway]" in q:
            if state["n"] % 2 == 0:
                return MockResponse({"elements": [{"type": "way", "id": 1}]})
            else:
                return MockResponse({"elements": []})

        return MockResponse({"elements": []})

    return post


def make_post_both_water():
    """Factory: both sides detect water"""
    def post(*args, **kwargs):
        data = kwargs.get("data") or (args[1] if len(args) > 1 else "")
        q = ""
        if isinstance(data, dict):
            q = data.get("data", "")
        elif isinstance(data, str):
            q = data

        if "natural=coastline" in q:
            return MockResponse(_coastline_geom())
        if "natural=water" in q or "way[water]" in q or "waterway" in q:
            return MockResponse({"elements": [{"type": "way", "id": 1}]})
        return MockResponse({"elements": []})
    return post


def make_post_no_coastline():
    """Factory: no coastline found"""
    def post(*args, **kwargs):
        return MockResponse(_empty_elems())
    return post


def make_post_raise():
    """Factory: raises network error"""
    def post(*args, **kwargs):
        raise httpx.RequestError("simulated network error")
    return post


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
def beach_orientation():
    """Provides a BeachOrientation instance for tests"""
    return BeachOrientation()


@pytest.fixture(autouse=True)
def patch_httpx_post(monkeypatch):
    """
    Default mock for httpx.post (BeachOrientation tests).
    Tests can override with: monkeypatch.setattr(httpx, "post", make_...)
    """
    monkeypatch.setattr(httpx, "post", _default_post_factory())
    yield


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
COASTLINE_GEOM = _coastline_geom()
EMPTY_ELEMS = _empty_elems()