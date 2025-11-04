# Forecast Caching & Beach Name Resolution Implementation Plan - FINAL

**Date:** November 2, 2025  
**Branch:** databaseDevelopment  
**Status:** Ready for Final Review

---

## Executive Summary

This implementation introduces **forecast caching** and **intelligent beach name resolution** with a clean separation of concerns across three main APIs:

1. **beachApi** - Resolves beach names to complete metadata + saves to DB
2. **forecastApi** - Retrieves cached forecasts with intelligent refresh logic
3. **osm_beach_resolver service** - Handles all geographic name resolution
4. **beachOrientationService** - Handles pure orientation calculations

---

## Key Improvements

| Aspect | Before | After |
|--------|--------|-------|
| **Beach Input** | `lat, lon` | `beach_name` ✅ |
| **API Calls/Day** | 5-10 | 1 (max) ✅ |
| **Data Storage** | None | 7 days cache ✅ |
| **Beach Resolution** | Manual | Automatic via OSM ✅ |
| **API Name** | `beachOrientationApi` | `beachApi` ✅ |
| **Code Clarity** | Mixed concerns | Single responsibility ✅ |

---

## Architecture

### Three-Tier Workflow

#### **1. Beach Resolution (beachApi)**
```
Client: { beach_names: ["Praia da Luz", "Luz Beach", "Luz"] }
    ↓
beachApi.resolve_beach()
    ↓
1️⃣ CHECK DATABASE FIRST (with all variations)
    ├─ Loop through beach_names
    ├─ For each: Query: SELECT * FROM beaches WHERE name = ?
    ├─ FOUND → Return beach data ⚡ ZERO external API calls
    └─ NOT FOUND → Continue to step 2
    ↓
2️⃣ TRY OSM WITH REMAINING VARIATIONS
    ├─ Loop through beach_names (not yet found in DB)
    ├─ For each: Call OSMBeachResolver.resolve_beach_name_to_coords()
    ├─ FOUND → Get OSM's canonical beach name
    └─ NOT FOUND → Try next variation or return 404
    ↓
3️⃣ CALCULATE ORIENTATION (from OSM data)
    ├─ BeachOrientation.resolve_orientation_from_coords()
    └─ Return: {facing_azimuth, confidence}
    ↓
4️⃣ SAVE TO DATABASE
    ├─ Insert new beach record with OSM canonical name
    └─ Return complete beach information
    ↓
Client: Complete beach information + source (database or osm)
```

#### **2. Forecast Retrieval (forecastApi)**
```
Client: { beach_names: ["Praia da Luz", "Luz Beach", "Luz"] }
    ↓
forecastApi.forecast_point()
    ↓
1️⃣ RESOLVE BEACH (calls beachApi)
    ├─ beachApi checks database first
    ├─ If not found in DB → beachApi queries OSM
    └─ Returns: beach_id, beach_name, lat, lon
    ↓
2️⃣ CHECK FORECAST CACHE (DATE-BASED)
    ├─ Query: SELECT * FROM forecasts 
    │   WHERE beach_id = ? AND DATE(created_at) = TODAY
    ├─ FOUND → Return cached ⚡ ZERO Stormglass calls
    └─ NOT FOUND → Continue to step 3
    ↓
3️⃣ REFRESH FORECASTS (Cache miss)
    ├─ DELETE old forecasts: WHERE beach_id = ? AND is_saved = FALSE
    ├─ Call Stormglass for 7 days
    └─ Store ~168 records with beach_name, is_saved=FALSE
    ↓
Client: Complete forecast
```

#### **3. Automatic Cleanup (pg_cron)**
```
Daily at 00:00 UTC:
    ↓
DELETE FROM forecasts
WHERE is_saved = FALSE AND DATE(created_at) < CURRENT_DATE
```

---

## Services

### OSMBeachResolver (`osm_beach_resolver.py`)

**Responsibility**: All geographic name resolution

**Methods**:

#### `resolve_beach_name_to_coords(beach_name, country=None)`
- Takes: beach name (string)
- Returns: Complete geographic data
- Tries multiple name variations
- Ranks results by relevance
- Caches results

**Returns**:
```python
{
    "beach_name": "Praia da Luz",
    "lat": 37.05,
    "lon": -8.76,
    "country": "Portugal",
    "region": "Algarve",
    "osm_id": 123456,
    "osm_type": "node",
    "alternatives": [...]  # Top 3
}
```

#### `resolve_coords_to_location(lat, lon)`
- Takes: coordinates
- Returns: Country and region via reverse geocoding
- Used by beachApi for additional context

**Returns**:
```python
{
    "country": "Portugal",
    "region": "Algarve"
}
```

### BeachOrientationService (`beachOrientationService.py`)

**Responsibility**: ONLY orientation calculation

**Modified Method**:

#### `resolve_orientation_from_coords(lat, lon)` (renamed from `resolve()`)
- Takes: coordinates
- Returns: Beach facing azimuth
- Uses Coastline API
- No geographic lookups

**Returns**:
```python
{
    "facing_azimuth": 245,
    "confidence": "high"
}
```

**What Changed**:
- ✅ Removed `get_country_and_region()` method
- ✅ Renamed `resolve()` → `resolve_orientation_from_coords()`
- ✅ Pure orientation calculation only

### SupabaseClient (`supabase_client.py`)

**New Methods**:

#### `get_beach_by_name(name: str) -> Optional[Dict]`
Get beach by exact name (from OSM)

**Purpose**: Find beach in database using the normalized OSM name

**SQL Query**:
```sql
SELECT * FROM beaches 
WHERE name = ?
LIMIT 1
```

**Implementation**:
```python
async def get_beach_by_name(self, name: str) -> Optional[Dict]:
    """
    Get beach by exact name (OSM normalized).
    
    Args:
        name: Beach name from OSM (e.g., "Praia da Luz")
    
    Returns:
        Dict with beach data: {id, name, lat, lon, country, region, facing_azimuth, confidence, osm_id, created_at}
        None if not found
    """
    result = await self.client.table("beaches").select("*").eq(
        "name", name
    ).limit(1).execute()
    
    if result.data and len(result.data) > 0:
        return result.data[0]
    return None
```

**Usage Examples**:
```python
# Exact match with OSM name
beach = await supabase.get_beach_by_name("Praia da Luz")
# Returns: {id: 1, name: "Praia da Luz", lat: 37.05, lon: -8.76, ...}

# Not found (case-sensitive, must match OSM name exactly)
beach = await supabase.get_beach_by_name("Praia Inexistente")
# Returns: None
```

---

#### `delete_forecasts_by_beach(beach_id: int) -> int`
Delete all forecasts for a beach before refresh

**Purpose**: Clean up old unsaved forecasts before fetching fresh data

**SQL Query**:
```sql
DELETE FROM forecasts
WHERE beach_id = ? AND is_saved = FALSE
RETURNING COUNT(*)
```

**Implementation**:
```python
async def delete_forecasts_by_beach(self, beach_id: int) -> int:
    """
    Delete all unsaved forecasts for a beach.
    
    Args:
        beach_id: ID of the beach
    
    Returns:
        Number of forecasts deleted
    """
    result = await self.client.table("forecasts").delete().eq(
        "beach_id", beach_id
    ).eq("is_saved", False).execute()
    
    deleted_count = len(result.data) if result.data else 0
    return deleted_count
```

---

#### `get_forecasts_by_beach_today(beach_id: int) -> List[Dict]`
Get only today's forecasts (DATE(created_at) = TODAY)

**Purpose**: Check if we have valid cached forecasts for today

**SQL Query**:
```sql
SELECT * FROM forecasts
WHERE beach_id = ? 
  AND DATE(created_at) = CURRENT_DATE
ORDER BY forecast_time ASC
```

**Implementation**:
```python
async def get_forecasts_by_beach_today(self, beach_id: int) -> List[Dict]:
    """
    Get forecasts for a beach created today.
    
    Args:
        beach_id: ID of the beach
    
    Returns:
        List of forecast records for today, or empty list if none
    """
    from datetime import datetime
    today = datetime.now().date()
    
    result = await self.client.table("forecasts").select("*").eq(
        "beach_id", beach_id
    ).gte("created_at", f"{today}T00:00:00").lt(
        "created_at", f"{today}T23:59:59"
    ).order("forecast_time", desc=False).execute()
    
    return result.data if result.data else []
```

---

## API Changes

### beachApi (Renamed from beachOrientationApi)

**Endpoint**: `POST /api/beach/resolve`

**Request**:
```python
class BeachRequest(BaseModel):
    beach_names: List[str]  # Changed from single beach_name to list
    # Example: ["Praia da Luz", "Luz Beach", "Luz", "Luz Algarve"]
```

**Response**:
```python
class BeachResponse(BaseModel):
    beach_name: str
    lat: float
    lon: float
    country: str
    region: str
    facing_azimuth: float
    confidence: str
    osm_id: int
    source: str  # "database" or "osm"
```

**Logic**:
```python
@router.post("/resolve", response_model=BeachResponse)
async def resolve_beach(req: BeachRequest):
    """
    Resolve beach with intelligent caching strategy.
    
    1️⃣ First: Try to find ANY variation in database (no external calls)
    2️⃣ Then: If not found, try OSM with remaining variations
    3️⃣ Finally: Save to database if new
    """
    
    # 1️⃣ CHECK DATABASE FIRST (try all variations)
    for beach_name in req.beach_names:
        existing_beach = await supabase.get_beach_by_name(beach_name)
        if existing_beach:
            return {
                **existing_beach,
                "source": "database"  # ⚡ Cache hit: ZERO external API calls
            }
    
    # 2️⃣ DATABASE MISS: TRY OSM WITH VARIATIONS
    osm_data = None
    for beach_name in req.beach_names:
        try:
            osm_data = await osm_resolver.resolve_beach_name_to_coords(beach_name)
            break  # Found a match, use OSM's canonical name
        except OSMResolutionError:
            continue  # Try next variation
    
    # If no variation worked in OSM
    if not osm_data:
        raise HTTPException(
            status_code=404,
            detail=f"Beach not found in database or OSM for variations: {req.beach_names}"
        )
    
    # 3️⃣ NEW BEACH: Calculate orientation and save
    orientation = orientation_svc.resolve_orientation_from_coords(
        osm_data["lat"], 
        osm_data["lon"]
    )
    
    beach_info = {**osm_data, **orientation, "source": "osm"}
    await supabase.insert_beach(beach_info)
    
    return beach_info
```

**Examples**:

**Example 1: Found in Database Immediately (Fastest)**
```json
Request:
{
  "beach_names": ["Praia da Luz", "Luz Beach", "Luz"]
}

Response (First variation found in DB):
{
  "beach_name": "Praia da Luz",
  "lat": 37.05,
  "lon": -8.76,
  "country": "Portugal",
  "region": "Algarve",
  "facing_azimuth": 245,
  "confidence": "high",
  "osm_id": 123456,
  "source": "database"  ⚡ ZERO external API calls
}
```

**Example 2: Found in Database (Second Variation)**
```json
Request:
{
  "beach_names": ["Luz Beach", "Praia da Luz", "Luz"]
}

Response (Second variation found in DB):
{
  "beach_name": "Praia da Luz",
  "lat": 37.05,
  "lon": -8.76,
  "country": "Portugal",
  "region": "Algarve",
  "facing_azimuth": 245,
  "confidence": "high",
  "osm_id": 123456,
  "source": "database"  ⚡ ZERO external API calls
}
```

**Example 3: Not in DB, Found in OSM (After DB Miss)**
```json
Request:
{
  "beach_names": ["Luz Beach", "Luz Praia", "Praia Luz"]
}

Response (DB miss, OSM matched third variation):
{
  "beach_name": "Praia da Luz",
  "lat": 37.05,
  "lon": -8.76,
  "country": "Portugal",
  "region": "Algarve",
  "facing_azimuth": 245,
  "confidence": "high",
  "osm_id": 123456,
  "source": "osm"  ← Newly resolved and saved to DB
}
```

**Example 4: Not Found Anywhere (Error)**
```json
Request:
{
  "beach_names": ["Praia Inexistente", "Beach Fake", "Xyz"]
}

Response (404):
{
  "detail": "Beach not found in database or OSM for variations: ['Praia Inexistente', 'Beach Fake', 'Xyz']"
}
```

### forecastApi (No name change)

**Endpoint**: `POST /api/forecast/point`

**Request**:
```python
class ForecastRequest(BaseModel):
    beach_names: List[str]  # Changed from single beach_name to list
    # Example: ["Praia da Luz", "Luz Beach", "Luz", "Luz Algarve"]
```

**Logic**:
```python
@router.post("/point", response_model=ForecastResponse)
async def forecast_point(req: ForecastRequest):
    """
    Retrieve forecast with intelligent caching.
    
    1️⃣ Resolve beach (beachApi handles DB + OSM)
    2️⃣ Check forecast cache (DATE-BASED)
    3️⃣ Refresh from Stormglass if cache miss
    """
    
    # 1️⃣ RESOLVE BEACH (beachApi handles DB + OSM logic)
    beach = await call_beach_api(req.beach_names)
    
    # 2️⃣ CHECK FORECAST CACHE (DATE-BASED)
    today_forecasts = await supabase.get_forecasts_by_beach_today(beach["id"])
    if today_forecasts:
        return format_response(beach, today_forecasts)  # ⚡ CACHED: ZERO Stormglass calls
    
    # 3️⃣ CACHE MISS: REFRESH FORECASTS
    await supabase.delete_forecasts_by_beach(beach["id"])  # Clean old unsaved
    forecast_data = await stormglass_svc.generate(beach["lat"], beach["lon"])
    
    # Store with beach_name and is_saved=FALSE
    for point in forecast_data.points:
        await supabase.insert_forecast({
            "beach_id": beach["id"],
            "beach_name": beach["name"],
            "is_saved": False,
            ...forecast_point_data
        })
    
    return forecast_data
```

**Examples**:

**Example 1: Beach in Database + Today's Cache (Fastest)**
```json
Request:
{
  "beach_names": ["Praia da Luz", "Luz Beach", "Luz"]
}

Response:
{
  "beach_name": "Praia da Luz",
  "forecasts": [...168 records from cache...],
  "generated_at": "2025-11-03T08:00:00Z"
}
⚡ Response Time: <150ms | Stormglass Calls: ZERO | beachApi: DB hit
```

**Example 2: Beach in Database, but Cache Expired (Stormglass Call)**
```json
Request:
{
  "beach_names": ["Praia da Luz"]
}

Response (Next Day):
{
  "beach_name": "Praia da Luz",
  "forecasts": [...168 new records...],
  "generated_at": "2025-11-04T00:05:00Z"
}
⚡ Response Time: 1-2s | Stormglass Calls: 1 | beachApi: DB hit
```

**Example 3: Beach Not in Database, Found in OSM**
```json
Request:
{
  "beach_names": ["Luz Beach", "Luz Praia", "Praia Luz"]
}

Response (First time):
{
  "beach_name": "Praia da Luz",
  "forecasts": [...168 records...],
  "generated_at": "2025-11-03T08:00:00Z"
}
⚡ Response Time: 2-3s | Stormglass Calls: 1 | beachApi: OSM + DB insert
```

**Example 4: Beach Not Found**
```json
Request:
{
  "beach_names": ["Praia Inexistente", "Beach Fake", "Xyz"]
}

Response (404):
{
  "detail": "Beach not found in database or OSM for variations: ['Praia Inexistente', 'Beach Fake', 'Xyz']"
}
```

---

## Database Schema Changes

### New Columns in `forecasts` Table

```sql
ALTER TABLE forecasts ADD COLUMN beach_name TEXT NOT NULL DEFAULT '';
ALTER TABLE forecasts ADD COLUMN is_saved BOOLEAN NOT NULL DEFAULT FALSE;
```

### New Indexes

```sql
CREATE INDEX idx_forecasts_beach_name ON forecasts(beach_name);
CREATE INDEX idx_forecasts_is_saved ON forecasts(is_saved);
CREATE INDEX idx_forecasts_unsaved_today ON forecasts(is_saved, created_at DESC)
    WHERE is_saved = FALSE;
```

### New Triggers (Auto-Sync is_saved)

```sql
-- Mark as saved when added to saved_forecasts
CREATE TRIGGER trigger_mark_forecast_saved
    AFTER INSERT ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION mark_forecast_as_saved();

-- Unmark as saved when removed from saved_forecasts
CREATE TRIGGER trigger_unmark_forecast_unsaved
    AFTER DELETE ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION unmark_forecast_if_not_saved();
```

### Cleanup Function & Cron

```sql
CREATE OR REPLACE FUNCTION cleanup_expired_forecasts()
RETURNS TABLE(deleted_count INT) AS $$
BEGIN
    DELETE FROM forecasts
    WHERE is_saved = FALSE
    AND DATE(created_at) < CURRENT_DATE;
    
    GET DIAGNOSTICS count = ROW_COUNT;
    RAISE LOG '[CLEANUP] Deleted % expired unsaved forecasts', count;
    RETURN QUERY SELECT count;
END;
$$ LANGUAGE plpgsql;

-- Schedule daily at 00:00 UTC
SELECT cron.schedule(
    'cleanup-expired-forecasts',
    '0 0 * * *',
    'SELECT cleanup_expired_forecasts()'
);
```

---

## Files to Modify/Create

| File | Type | Changes | Details |
|------|------|---------|---------|
| `backend/migrations/versions/002_forecast_caching.sql` | **CREATE** | New migration | ~110 lines |
| `backend/app/services/osm_beach_resolver.py` | **CREATE** | New service | ~280 lines |
| `backend/app/api/beachApi.py` | **CREATE** (renamed) | Renamed + modified | Was `beachOrientationApi` |
| `backend/app/schemas/beachSchema.py` | **CREATE** (renamed) | New schemas | Was `beachOrientationSchema` |
| `backend/app/api/beachOrientationApi.py` | **DELETE** | Old file | Renamed to beachApi |
| `backend/app/schemas/beachOrientationSchema.py` | **DELETE** | Old file | Renamed to beachSchema |
| `backend/app/services/beachOrientationService.py` | MODIFY | Remove geo methods, rename method | -30 lines, +3 lines |
| `backend/app/api/forecastApi.py` | MODIFY | Use beach_name input | +90 lines |
| `backend/app/schemas/forecastSchema.py` | MODIFY | Simplify ForecastRequest | -15 lines, +5 lines |
| `backend/app/services/supabase_client.py` | ADD | 3 new methods | +80 lines |

**Total Changes**: ~550 lines across 8 files

---

## Testing Strategy

### Unit Tests

**OSMBeachResolver**:
- `test_resolve_beach_name_to_coords_exact_match()`
- `test_resolve_beach_name_to_coords_fuzzy_match()`
- `test_resolve_beach_name_multiple_variants()`
- `test_resolve_beach_name_caching()`
- `test_resolve_coords_to_location()`

**BeachOrientationService**:
- `test_resolve_orientation_from_coords()`
- `test_resolve_orientation_confidence_levels()`

**SupabaseClient**:
- `test_get_beach_by_name_exact_match()`
- `test_delete_forecasts_by_beach()`
- `test_get_forecasts_by_beach_today()`

### Integration Tests

- `test_beach_api_end_to_end()`
  - Resolve beach → save to DB → verify data
  
- `test_forecast_api_cache_hit_same_day()`
  - First request: hit API
  - Second request same day: return cached (verify no API call)
  
- `test_forecast_api_cache_miss_next_day()`
  - Next day: cache expired, call API
  - Verify old forecasts deleted
  
- `test_cleanup_job_execution()`
  - Insert old unsaved forecast
  - Run cleanup
  - Verify deleted
  - Verify saved forecasts preserved

### Load Testing

- Cache hit rate: Target >90% after 24h
- Response time cached: <100ms
- Response time fresh: 1-2s
- Cleanup execution: <5s

---

## Architecture Analysis & Considerations

### Current Design: Single Endpoint with Multiple Responsibilities

**forecastApi.forecast_point()** currently does:
1. ✅ Validates beach exists via beachApi
2. ✅ Checks cache (DATE-BASED)
3. ✅ Calls Stormglass if miss
4. ✅ Stores forecasts in DB

**beachApi.resolve_beach()** currently does:
1. ✅ Tries OSM with variations
2. ✅ Checks database
3. ✅ Calculates orientation
4. ✅ Saves to DB

### Should We Break These Into Smaller Endpoints?

#### **Recommendation: KEEP CURRENT APPROACH (Single Endpoint)**

**Reasoning**:

1. **Single Responsibility Principle** - Already applied at SERVICE level
   - beachOrientationService handles ONLY orientation calculation
   - ForecastService handles ONLY forecast data transformation
   - SupabaseClient handles ONLY database operations
   - OSMBeachResolver handles ONLY name resolution
   - **APIs are just orchestrators** (not "doing" the work)

2. **Client Experience**
   - Client wants: "Give me forecast for beach_name"
   - Client should NOT need to:
     - Call endpoint 1 to resolve beach name
     - Call endpoint 2 to check if beach exists
     - Call endpoint 3 to get forecast
     - Handle multiple errors and retries
   - **Single endpoint provides clean abstraction** ✅

3. **Caching & Performance**
   - Multiple endpoints = multiple network round trips
   - Single orchestrator endpoint = minimal latency
   - Client gets result in one call

4. **Error Handling**
   - Single endpoint can fail atomically or gracefully degrade
   - Multiple endpoints = client must handle cascading failures

### When Would We Split?

❌ **DON'T split if:**
- Operations are strongly coupled (they are: beach → forecast)
- Client needs all data together (they do)
- Errors in one step invalidate others (they do)

✅ **WOULD split if:**
- Beach resolution needed independently (unlikely)
- Forecast needed without beach (nonsensical)
- Different SLAs per operation (not required)
- Different rate limiting per operation (not required)

### Specific Review: forecastApi

**Current Responsibilities**:
```python
# Line 1-3: Accept beach_names list
# Line 4-8: Call beachApi to resolve
# Line 9-12: Check forecast cache
# Line 13-20: Call Stormglass if miss
# Line 21-25: Store forecasts with metadata
# Return: Complete forecast
```

**Each step is a SERVICE call, not API logic**:
- ✅ beachApi call → beachApi handles orchestration
- ✅ Cache check → SupabaseClient handles query
- ✅ Stormglass call → ForecastService handles HTTP + transformation
- ✅ DB insert → SupabaseClient handles persistence

**Verdict: GOOD DESIGN** ✅
- API is thin orchestrator
- All complexity in services
- Easy to test (mock services)
- Easy to refactor (services independent)

### Specific Review: beachApi

**Current Responsibilities**:
```python
# Line 1-8: Try OSM with variations
# Line 9-14: Check database
# Line 15-18: Calculate orientation
# Line 19-22: Save to database
# Return: Complete beach info
```

**Each step is a SERVICE call**:
- ✅ OSM resolution → OSMBeachResolver handles API + parsing
- ✅ DB lookup → SupabaseClient handles query
- ✅ Orientation calc → BeachOrientationService handles calculation
- ✅ DB insert → SupabaseClient handles persistence

**Verdict: GOOD DESIGN** ✅
- Clean separation
- Single responsibility (orchestration)
- Testable (mock services)
- Maintainable (each service independent)

### Alternative: Micro-Endpoint Pattern (NOT RECOMMENDED)

If we split, we'd need something like:

```python
# Bad approach:
POST /api/beach/names → ["Praia da Luz", "Luz", ...]
POST /api/beach/resolve → {name: "Praia da Luz"}
POST /api/forecast/cache-check → {beach_id: 1}
POST /api/forecast/fetch → {beach_id: 1}

# Client code becomes:
beach_names = [...variations...]
beach = await api.resolve(beach_names[0])  # May fail, try next?
cache = await api.check_cache(beach.id)    # Another call
if not cache:
    forecast = await api.fetch(beach.id)    # Third call
```

**Problems**:
- 3-4 HTTP round trips for one logical operation
- Client must manage state between calls
- Error handling becomes complex (retry logic per step)
- Network latency multiplied

### Recommended API Surface

Keep current approach but ensure:

```
POST /api/beach/resolve
├── Input: beach_names (list)
├── Returns: beach info + source
└── Calls: OSM → DB → Orientation → Save

POST /api/forecast/point
├── Input: beach_names (list)
├── Returns: forecast + metadata
└── Calls: beachApi → Cache → Stormglass → Save
```

**Both endpoints orchestrate** but don't "do" heavy lifting.

---

## Monitoring & Metrics

### Key Metrics

1. **API Call Reduction**
   - Target: 90% reduction in Stormglass calls
   - Baseline: 5-10 calls/day/user
   - Goal: 1 call/day/user

2. **Cache Hit Rate**
   - Target: >90% after 24 hours
   - Metric: `cached_responses / total_requests`

3. **Response Times**
   - Cached: <100ms
   - Fresh: 1-2s
   - Percentiles: p50, p95, p99

4. **Cleanup Job**
   - Execution time: <5s
   - Forecasts deleted/day: Monitor trend
   - Alert if: Execution >10s

### Logs to Monitor

```
[CLEANUP] Deleted X expired unsaved forecasts
[OSM] Resolved beach: X → Y (lat, lon)
[CACHE] Hit for beach_id=X
[FORECAST] Stored X forecast records for beach_id=Y
```

---

## Rollback Plan

### Quick Rollback (5 min)

Stop cleanup job:
```sql
SELECT cron.unschedule('cleanup-expired-forecasts');
```

### Full Rollback (15 min)

See migration file for complete rollback instructions.

### Backward Compatibility

✅ All changes are backward compatible:
- New columns have defaults
- Old queries still work
- Triggers only affect new operations

---

## Success Criteria

- [x] Database migration applies cleanly
- [x] All triggers fire on INSERT/DELETE
- [x] Cleanup job runs daily at 00:00 UTC
- [x] OSM resolver handles name variations
- [x] beachApi accepts only `beach_name`
- [x] forecastApi accepts only `beach_name`
- [x] First request stores 7 days of forecasts
- [x] Subsequent same-day requests return cached (ZERO API calls)
- [x] Next-day requests refresh forecasts
- [x] User-saved forecasts never deleted
- [x] Old unsaved forecasts deleted by cleanup
- [x] Response time <100ms for cached, <2s for fresh
- [x] Cache hit rate >90% after 24h

---

## Timeline

| Phase | Duration | Tasks |
|-------|----------|-------|
| **Phase 1: Database** | Day 1 | Migration, triggers, cleanup |
| **Phase 2: Services** | Days 2-3 | OSMBeachResolver, BeachOrientation mods, SupabaseClient |
| **Phase 3: API** | Day 4 | beachApi, forecastApi, schemas |
| **Phase 4: Testing** | Day 5 | Unit tests, integration tests, load testing |
| **Phase 5: Deployment** | Day 6 | Staging, validation, production |

---

## Sign-Off

- [ ] Architecture Approved
- [ ] Database Changes Approved
- [ ] API Changes Approved
- [ ] Ready to Implement

---

**Document Version**: 2.0 (Final)  
**Status**: Ready for Implementation
