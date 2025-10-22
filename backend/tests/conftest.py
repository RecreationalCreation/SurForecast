import pytest
import httpx

class MockResponse:
    def __init__(self, data):
        self._data = data

    def json(self):
        return self._data

    def raise_for_status(self):
        # behave as requests.Response.raise_for_status (no-op for 2xx)
        return None

def _default_post_factory():
    """
    Returns a post(...) function that simulates Overpass API responses:
    - First call with natural=coastline -> returns a simple coastline geometry (two points).
    - Next two calls (water checks) alternate: first water call returns non-empty -> True,
      second returns empty -> False. This yields w1=True, w2=False for orientation logic.
    - Any other queries return empty elements.
    """
    state = {"n": 0}

    def post(*args, **kwargs):
        state["n"] += 1
        data = kwargs.get("data") or (args[1] if len(args) > 1 else {})
        # data may be dict {'data': q} or raw string
        q = ""
        if isinstance(data, dict):
            q = data.get("data", "")
        elif isinstance(data, str):
            q = data

        # coastline query
        if "natural=coastline" in q:
            # simple straight coastline geometry (lon,lat pairs)
            return MockResponse({
                "elements": [
                    {
                        "type": "way",
                        "geometry": [
                            {"lat": 33.999, "lon": -118.001},
                            {"lat": 34.001, "lon": -117.999}
                        ]
                    }
                ]
            })

        # water queries: alternate returning a non-empty result and empty result
        if "natural=water" in q or "way[water]" in q or "waterway" in q or "way[waterway]" in q:
            if state["n"] % 2 == 0:
                return MockResponse({"elements": [{"type": "way", "id": 1}]})
            else:
                return MockResponse({"elements": []})

        # default empty
        return MockResponse({"elements": []})

    return post

@pytest.fixture(autouse=True)
def patch_httpx_post(monkeypatch):
    """
    Autouse fixture that patches httpx.post to our deterministic mock for tests.
    Individual tests may override monkeypatch if they need different behavior.
    """
    monkeypatch.setattr(httpx, "post", _default_post_factory())
    yield
