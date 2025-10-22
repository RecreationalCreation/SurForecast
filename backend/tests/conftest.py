import pytest
import httpx

# Shared small helper for test responses so we don't repeat code across test modules.
class MockResponse:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        # mimic requests/HTTPX behavior: no-op for successful responses
        return None

# Minimal canned geometries used by many tests
def _coastline_geom():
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
    return {"elements": []}

# Default post() factory used by the autouse fixture. Deterministic: first coastline, then alternating water responses.
def _default_post_factory():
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

        # water-like queries: alternate non-empty / empty -> exercises asymmetric water detection
        if "natural=water" in q or "way[water]" in q or "waterway" in q or "way[waterway]" in q:
            if state["n"] % 2 == 0:
                return MockResponse({"elements": [{"type": "way", "id": 1}]})
            else:
                return MockResponse({"elements": []})

        # default empty
        return MockResponse({"elements": []})

    return post

# Reusable factories exposed to tests for custom scenarios
def make_post_both_water():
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
            # always return non-empty -> both sides are water
            return MockResponse({"elements": [{"type": "way", "id": 1}]})
        return MockResponse({"elements": []})
    return post

def make_post_no_coastline():
    def post(*args, **kwargs):
        return MockResponse(_empty_elems())
    return post

def make_post_raise():
    def post(*args, **kwargs):
        raise httpx.RequestError("simulated network error")
    return post

@pytest.fixture(autouse=True)
def patch_httpx_post(monkeypatch):
    """
    Install a sensible default mock for httpx.post for all tests.
    Individual tests can override monkeypatch.setattr(httpx, 'post', make_...)
    to simulate other behaviors.
    """
    monkeypatch.setattr(httpx, "post", _default_post_factory())
    yield
