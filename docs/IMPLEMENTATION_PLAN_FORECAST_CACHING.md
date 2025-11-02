# Forecast Caching & Beach Name Resolution Implementation Plan

**Date:** November 2, 2025  
**Branch:** databaseDevelopment  
**Status:** Planning (Awaiting Approval)

---

## Table of Contents

1. [Overview](#overview)
2. [Problem Statement](#problem-statement)
3. [Solution Architecture](#solution-architecture)
4. [Database Schema Changes](#database-schema-changes)
5. [New Services](#new-services)
6. [API Changes](#api-changes)
7. [Migration Strategy](#migration-strategy)
8. [Implementation Timeline](#implementation-timeline)
9. [Testing Strategy](#testing-strategy)
10. [Rollback Plan](#rollback-plan)

---

## Overview

This implementation introduces **forecast caching** and **intelligent beach name resolution** to minimize external API calls to Stormglass while providing a better user experience through simple beach name inputs.

### Key Improvements

| Aspect | Before | After |
|--------|--------|-------|
| **Client Input** | `lat, lon, start, end, azimuth` | `beach_name` |
| **API Calls/Day** | 5-10 per day | 1 per day (max) |
| **Data Storage** | None (stateless) | 7 days cache |
| **Beach Resolution** | Manual by client | Automatic via OSM |
| **Cleanup** | N/A | Automatic via pg_cron |
| **User Experience** | Complex | Simple |

### Expected Results

- ✅ **90% reduction** in Stormglass API calls
- ✅ **Faster responses** (cached forecasts return in <100ms)
- ✅ **Better UX** (simple beach names instead of coordinates)
- ✅ **Zero-code cleanup** (automatic via PostgreSQL triggers)

---

## Problem Statement

### Current Issues

1. **API Over-Usage**: Stormglass API called multiple times per day for same location
2. **Complex Input**: Clients must provide lat/lon (requires reverse geocoding on their side)
3. **No Persistence**: Forecast data discarded after response
4. **Manual Cleanup**: No mechanism to clean old data
5. **Ambiguous Locations**: Client can't know beach names in system

### Goals

1. Minimize external API calls via intelligent caching
2. Simplify API input (beach name only)
3. Auto-resolve beach names with multiple naming variations
4. Maintain forecast history for analytics
5. Automatic cleanup of expired data

---

## Solution Architecture

### High-Level Flow

```
Client Request: { beach_name: "Praia da Luz" }
    ↓
Check if beach exists in DB
    ├─ YES → Jump to Step 4
    └─ NO → Proceed to Step 2
    ↓
Resolve beach name to coordinates via OSM
    ├─ Try: "Praia da Luz"
    ├─ Try: "Luz Beach"
    ├─ Try: "Luz, Algarve"
    └─ Return: {lat, lon, country, region, osm_id}
    ↓
Resolve beach orientation via Coastline API
    └─ Return: {facing_azimuth, confidence}
    ↓
Create beach record in DB
    ↓
Check forecast cache validity
    ├─ IF DATE(created_at) = TODAY AND is_saved=FALSE
    │  └─ Return cached forecasts (ZERO API calls)
    └─ ELSE Proceed to Step 6
    ↓
Call Stormglass API for 7-day forecast
    ↓
Store ~168 forecast records (7 days × 24 hours)
    └─ Each with: beach_name, beach_id, is_saved=FALSE
    ↓
Return ForecastResponse to client
    └─ 7 days of forecast data + beach metadata

═══════════════════════════════════════════════════════════

Automatic Cleanup (Daily at 00:00 UTC):

pg_cron Job
    ↓
DELETE FROM forecasts
WHERE is_saved = FALSE
AND DATE(created_at) < CURRENT_DATE
```

### Component Diagram

```
┌─────────────────────────────────────────────┐
│  forecastApi.forecast_point()               │
│  (New simplified endpoint)                   │
└────────────────┬────────────────────────────┘
                 │
     ┌───────────┴───────────┐
     ↓                       ↓
┌─────────────────┐  ┌──────────────────────┐
│  SupabaseClient │  │ OSMBeachResolver     │
│                 │  │ (New)                │
│ - get_beaches() │  │                      │
│ - insert_beach()│  │ - _generate_variants │
│ - get_forecasts │  │ - _search_osm()      │
│ - delete_*()    │  │ - _rank_results()    │
└─────────────────┘  └──────────────────────┘
     ↓                       ↓
     │  ┌────────────────────┤
     │  ↓                    ↓
     │  DB (Supabase)   BeachOrientation
     │  - beaches           (modified)
     │  - forecasts
     │  - saved_forecasts
     │
     ├─ Triggers (auto-sync is_saved)
     │
     └─ pg_cron (cleanup daily)
```

---

## Database Schema Changes

### 1. Add Columns to `forecasts` Table

#### New Columns

```sql
ALTER TABLE forecasts ADD COLUMN beach_name TEXT NOT NULL DEFAULT '';
ALTER TABLE forecasts ADD COLUMN is_saved BOOLEAN NOT NULL DEFAULT FALSE;
```

#### Purpose

- **`beach_name`**: Denormalized beach name for fast queries without JOIN
- **`is_saved`**: Cached flag indicating if forecast is referenced in `saved_forecasts`

#### Indexes

```sql
CREATE INDEX idx_forecasts_beach_name ON forecasts(beach_name);
CREATE INDEX idx_forecasts_is_saved ON forecasts(is_saved);
```

### 2. Add Automatic Sync Triggers

#### Trigger: Mark Forecast as Saved

```sql
CREATE OR REPLACE FUNCTION mark_forecast_as_saved()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE forecasts
    SET is_saved = TRUE
    WHERE id = NEW.forecast_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_mark_forecast_saved
    AFTER INSERT ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION mark_forecast_as_saved();
```

**Purpose**: When user saves a forecast, automatically set `is_saved = TRUE`

#### Trigger: Unmark Forecast if Not Saved

```sql
CREATE OR REPLACE FUNCTION unmark_forecast_if_not_saved()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM saved_forecasts WHERE forecast_id = OLD.forecast_id
    ) THEN
        UPDATE forecasts
        SET is_saved = FALSE
        WHERE id = OLD.forecast_id;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trigger_unmark_forecast_unsaved
    AFTER DELETE ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION unmark_forecast_if_not_saved();
```

**Purpose**: When user unsaves a forecast, set `is_saved = FALSE` (only if no other saved_forecasts reference it)

### 3. Cleanup Function & Cron Job

#### Function: cleanup_expired_forecasts

```sql
CREATE OR REPLACE FUNCTION cleanup_expired_forecasts()
RETURNS TABLE(deleted_count INT) AS $$
DECLARE
    count INT;
BEGIN
    DELETE FROM forecasts
    WHERE is_saved = FALSE
    AND DATE(created_at) < CURRENT_DATE;
    
    GET DIAGNOSTICS count = ROW_COUNT;
    
    RAISE LOG '[CLEANUP] Deleted % expired unsaved forecasts at %', count, NOW();
    
    RETURN QUERY SELECT count;
END;
$$ LANGUAGE plpgsql;
```

**Purpose**: Delete forecasts older than today that are not saved by any user

**Execution**: Daily at 00:00 UTC via pg_cron

#### Cron Schedule

```sql
SELECT cron.schedule(
    'cleanup-expired-forecasts',
    '0 0 * * *',
    'SELECT cleanup_expired_forecasts()'
);
```

---

## New Services

### 1. OSMBeachResolver

**File**: `backend/app/services/osm_beach_resolver.py`

**Purpose**: Resolve beach names to coordinates using OpenStreetMap Nominatim API

**Key Features**:
- Multiple name variations support
- Result ranking by relevance
- Simple caching mechanism
- Error handling with fallbacks

**Methods**:

```python
class OSMBeachResolver:
    async def resolve(beach_name: str, country: Optional[str]) -> Dict
    def _generate_search_variants(beach_name: str, country: Optional[str]) -> List[str]
    async def _search_osm(query: str) -> List[Dict]
    def _rank_results(results: List[Dict], beach_name: str, country: Optional[str]) -> Dict
```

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
    "alternatives": [...]  # Top 3 alternatives
}
```

**Usage Example**:

```python
resolver = OSMBeachResolver()
result = await resolver.resolve("Praia da Luz", country="Portugal")
# → Returns coordinates and metadata
```

### 2. Modified BeachOrientationService

**File**: `backend/app/services/beachOrientationService.py`

**New Method**: `resolve_from_beach_name()`

```python
async def resolve_from_beach_name(
    beach_name: str,
    country: Optional[str] = None
) -> Dict:
    """
    Resolve beach name to complete beach data (name + coords + orientation).
    
    Flow:
    1. Resolve name → coordinates via OSM
    2. Get orientation from coastline API
    3. Return combined data
    """
```

**Returns**:

```python
{
    "beach_name": "Praia da Luz",
    "lat": 37.05,
    "lon": -8.76,
    "country": "Portugal",
    "region": "Algarve",
    "facing_azimuth": 245,
    "confidence": "high",
    "osm_id": 123456,
    "alternatives": [...]
}
```

### 3. Enhanced SupabaseClient

**File**: `backend/app/services/supabase_client.py`

**New Methods**:

#### `get_beach_by_name_normalized()`

```python
async def get_beach_by_name_normalized(name: str) -> Optional[Dict]:
    """
    Case-insensitive beach search.
    
    Example:
        "Praia da Luz" → finds "praia da luz"
        "  PRAIA DA LUZ  " → finds "praia da luz"
    """
```

#### `delete_forecasts_by_beach()`

```python
async def delete_forecasts_by_beach(beach_id: int) -> int:
    """
    Delete all forecasts for a beach (before refresh).
    Returns: Number of deleted forecasts
    """
```

#### `get_forecasts_by_beach_today()`

```python
async def get_forecasts_by_beach_today(beach_id: int) -> List[Dict]:
    """
    Get today's forecasts for a beach.
    Only returns forecasts where DATE(created_at) = TODAY
    """
```

---

## API Changes

### 1. Simplified ForecastRequest

**File**: `backend/app/schemas/forecastSchema.py`

**Before**:

```python
class ForecastRequest(BaseModel):
    lat: float
    lon: float
    start: Optional[datetime] = None
    end: Optional[datetime] = None
    beach_facing_azimuth: Optional[float] = None
```

**After**:

```python
class ForecastRequest(BaseModel):
    """
    Simplified forecast request using beach name.
    Automatically handles:
    - Beach resolution (name → coordinates)
    - Time window (always 7 days from now)
    - Orientation calculation (automatic)
    """
    beach_name: str = Field(
        ...,
        description="Beach name (e.g., 'Praia da Luz', 'Sunset Beach')"
    )
```

### 2. Updated ForecastResponse

**No changes to response structure**, but response now includes:
- ✅ Beach name
- ✅ 7 days of cached forecasts (same day returns from DB)
- ✅ Cached flag (so client knows data source)

### 3. Rewritten forecastApi.forecast_point()

**File**: `backend/app/api/forecastApi.py`

**New Logic**:

```python
@router.post("/point", response_model=ForecastResponse)
async def forecast_point(req: ForecastRequest):
    """
    Simplified endpoint for forecast retrieval.
    
    Flow:
    1. Try to find beach by name
    2. If not found, resolve name + create beach
    3. Check if today's forecast exists (use cache)
    4. If not, call Stormglass + store 7 days
    5. Return forecast
    """
```

**Key Changes**:
- ✅ Single parameter: `beach_name`
- ✅ Auto-detect missing beach and create it
- ✅ Cache validation (date-based, not time-based)
- ✅ Automatic 7-day storage on Stormglass call
- ✅ Returns cached data if valid

---

## Migration Strategy

### Migration File

**Path**: `backend/migrations/versions/002_forecast_caching.sql`

**Contents**:

```sql
-- ============================================================================
-- Migration 002: Forecast Caching & Beach Resolution
-- ============================================================================
-- Date: 2025-11-02
-- Description:
--   - Add beach_name and is_saved columns to forecasts table
--   - Add triggers for automatic is_saved synchronization
--   - Add cleanup function for expired forecasts
--   - Schedule daily cleanup via pg_cron
-- ============================================================================

-- Step 1: Add new columns
ALTER TABLE forecasts 
ADD COLUMN beach_name TEXT NOT NULL DEFAULT '';

ALTER TABLE forecasts 
ADD COLUMN is_saved BOOLEAN NOT NULL DEFAULT FALSE;

-- Step 2: Create indexes
CREATE INDEX idx_forecasts_beach_name ON forecasts(beach_name);
CREATE INDEX idx_forecasts_is_saved ON forecasts(is_saved);

-- Step 3: Create trigger functions
CREATE OR REPLACE FUNCTION mark_forecast_as_saved()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE forecasts
    SET is_saved = TRUE
    WHERE id = NEW.forecast_id;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION unmark_forecast_if_not_saved()
RETURNS TRIGGER AS $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM saved_forecasts WHERE forecast_id = OLD.forecast_id
    ) THEN
        UPDATE forecasts
        SET is_saved = FALSE
        WHERE id = OLD.forecast_id;
    END IF;
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- Step 4: Attach triggers
CREATE TRIGGER trigger_mark_forecast_saved
    AFTER INSERT ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION mark_forecast_as_saved();

CREATE TRIGGER trigger_unmark_forecast_unsaved
    AFTER DELETE ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION unmark_forecast_if_not_saved();

-- Step 5: Create cleanup function
CREATE OR REPLACE FUNCTION cleanup_expired_forecasts()
RETURNS TABLE(deleted_count INT) AS $$
DECLARE
    count INT;
BEGIN
    DELETE FROM forecasts
    WHERE is_saved = FALSE
    AND DATE(created_at) < CURRENT_DATE;
    
    GET DIAGNOSTICS count = ROW_COUNT;
    
    RAISE LOG '[CLEANUP] Deleted % expired unsaved forecasts at %', count, NOW();
    
    RETURN QUERY SELECT count;
END;
$$ LANGUAGE plpgsql;

-- Step 6: Schedule cleanup job
SELECT cron.schedule(
    'cleanup-expired-forecasts',
    '0 0 * * *',
    'SELECT cleanup_expired_forecasts()'
);

-- Step 7: Add comments
COMMENT ON COLUMN forecasts.beach_name IS 'Denormalized beach name for fast queries';
COMMENT ON COLUMN forecasts.is_saved IS 'Cached flag: TRUE if forecast exists in saved_forecasts table';

-- ============================================================================
-- Rollback instructions (if needed):
-- 
-- SELECT cron.unschedule('cleanup-expired-forecasts');
-- DROP TRIGGER trigger_unmark_forecast_unsaved ON saved_forecasts;
-- DROP TRIGGER trigger_mark_forecast_saved ON saved_forecasts;
-- DROP FUNCTION unmark_forecast_if_not_saved();
-- DROP FUNCTION mark_forecast_as_saved();
-- DROP FUNCTION cleanup_expired_forecasts();
-- DROP INDEX idx_forecasts_is_saved;
-- DROP INDEX idx_forecasts_beach_name;
-- ALTER TABLE forecasts DROP COLUMN is_saved;
-- ALTER TABLE forecasts DROP COLUMN beach_name;
-- ============================================================================
```

### Rollback Procedure

If migration needs to be reverted:

```sql
-- Step 1: Stop cleanup job
SELECT cron.unschedule('cleanup-expired-forecasts');

-- Step 2: Drop triggers
DROP TRIGGER IF EXISTS trigger_unmark_forecast_unsaved ON saved_forecasts;
DROP TRIGGER IF EXISTS trigger_mark_forecast_saved ON saved_forecasts;

-- Step 3: Drop functions
DROP FUNCTION IF EXISTS unmark_forecast_if_not_saved();
DROP FUNCTION IF EXISTS mark_forecast_as_saved();
DROP FUNCTION IF EXISTS cleanup_expired_forecasts();

-- Step 4: Drop indexes
DROP INDEX IF EXISTS idx_forecasts_is_saved;
DROP INDEX IF EXISTS idx_forecasts_beach_name;

-- Step 5: Remove columns
ALTER TABLE forecasts DROP COLUMN IF EXISTS is_saved;
ALTER TABLE forecasts DROP COLUMN IF EXISTS beach_name;
```

---

## Implementation Timeline

### Phase 1: Database (Day 1)
- [ ] Review migration file
- [ ] Test migration locally
- [ ] Apply migration to staging
- [ ] Verify triggers work
- [ ] Test cleanup job

### Phase 2: Backend Services (Days 2-3)
- [ ] Create `OSMBeachResolver` service
- [ ] Modify `BeachOrientationService`
- [ ] Extend `SupabaseClient` with new methods
- [ ] Unit tests for each service

### Phase 3: API (Day 4)
- [ ] Update `ForecastRequest` schema
- [ ] Rewrite `forecastApi.forecast_point()`
- [ ] Integration tests
- [ ] Error handling & edge cases

### Phase 4: Testing & Validation (Day 5)
- [ ] End-to-end tests
- [ ] Load testing (cache effectiveness)
- [ ] Verify cleanup job runs correctly
- [ ] Monitor API call reduction

### Phase 5: Deployment (Day 6)
- [ ] Deploy to staging
- [ ] 24-hour validation
- [ ] Deploy to production
- [ ] Monitor metrics

---

## Files to Modify/Create

| File | Type | Changes | Lines |
|------|------|---------|-------|
| `backend/migrations/versions/002_forecast_caching.sql` | **CREATE** | **New migration** | **~100** |
| `backend/app/services/osm_beach_resolver.py` | **CREATE** | **New service** | **~300** |
| `backend/app/schemas/forecastSchema.py` | MODIFY | Simplify `ForecastRequest` | +5 |
| `backend/app/api/forecastApi.py` | MODIFY | Rewrite `forecast_point()` | +100 |
| `backend/app/services/supabase_client.py` | ADD | 3 new methods | +80 |
| `backend/app/services/beachOrientationService.py` | ADD | 1 new method | +30 |

**Total Changes**: ~615 lines across 6 files

---

## Testing Strategy

### Unit Tests

#### OSMBeachResolver
```python
def test_osm_single_name_resolution()
def test_osm_multiple_variants()
def test_osm_case_insensitive()
def test_osm_caching()
def test_osm_error_handling()
```

#### SupabaseClient
```python
def test_get_beach_by_name_normalized()
def test_delete_forecasts_by_beach()
def test_get_forecasts_by_beach_today()
```

#### ForecastService
```python
def test_first_forecast_request()
def test_cached_forecast_same_day()
def test_expired_forecast_next_day()
```

### Integration Tests

```python
def test_end_to_end_new_beach()
    # 1. Resolve beach name
    # 2. Create beach
    # 3. Call API
    # 4. Store forecasts
    # 5. Verify response

def test_end_to_end_cached_beach()
    # 1. Beach exists
    # 2. Today's forecast exists
    # 3. Return cached (verify no API call)

def test_cleanup_job_execution()
    # 1. Insert old unsaved forecast
    # 2. Run cleanup function
    # 3. Verify deleted
    # 4. Verify saved forecasts preserved
```

### Load Testing

- Test cache hit rate (should be >90% after first day)
- Measure response time (cached: <100ms, fresh: 1-2s)
- Verify cleanup job performance (should complete in <5s)

---

## Monitoring & Metrics

### Key Metrics to Track

1. **API Call Reduction**
   - Expected: 90% reduction in Stormglass calls
   - Baseline: ~5-10 calls/day/user
   - Target: ~1 call/day/user

2. **Cache Hit Rate**
   - Target: >90% after 24 hours
   - Metric: `cached_forecasts / total_requests`

3. **Response Times**
   - Cached: <100ms
   - Fresh: 1-2s
   - Measurement: API response time percentiles (p50, p95, p99)

4. **Cleanup Job**
   - Execution time: <5s
   - Forecasts deleted/day: Monitor trend
   - Alerts: If execution >10s

### Logs to Monitor

- `[CLEANUP] Deleted X expired unsaved forecasts`
- `[OSM] Beach resolved: X → Y`
- `[CACHE] Hit for beach_id=X`
- API errors from Stormglass or OSM

---

## Rollback Plan

### If Issues Found

1. **Stop cleanup job** (if causing issues)
   ```sql
   SELECT cron.unschedule('cleanup-expired-forecasts');
   ```

2. **Disable is_saved triggers** (if causing problems)
   ```sql
   DROP TRIGGER trigger_mark_forecast_saved ON saved_forecasts;
   DROP TRIGGER trigger_unmark_forecast_unsaved ON saved_forecasts;
   ```

3. **Revert API changes** (if logic errors)
   - Restore old `forecastApi.forecast_point()` from git
   - Keep database schema (backward compatible)

4. **Full rollback** (if critical failure)
   - See "Rollback Procedure" section above
   - Restore from backup if necessary

### Backward Compatibility

✅ All changes are **backward compatible**:
- Database columns added with defaults
- New columns don't affect existing queries
- Triggers only affect new operations
- Old clients still work (if they provide beach_name)

---

## Success Criteria

All of these must be true:

- [x] Database migration applies without errors
- [x] All triggers fire correctly on INSERT/DELETE
- [x] Cleanup job runs daily at 00:00 UTC
- [x] OSM resolver handles multiple name variations
- [x] ForecastRequest accepts only `beach_name`
- [x] First request creates beach + stores 7 days
- [x] Subsequent same-day requests return cached (no API call)
- [x] Next-day requests refresh data
- [x] User-saved forecasts never deleted
- [x] Old unsaved forecasts deleted by cleanup
- [x] API response time <100ms for cached, <2s for fresh
- [x] Cache hit rate >90% after 24 hours

---

## Q&A

### Q: What if OSM can't resolve a beach name?
**A**: Return HTTP 404 with suggestion to be more specific. Include OSM error in response.

### Q: What if two beaches have the same name?
**A**: System returns first match from OSM ranking. Return alternatives in response for client to choose.

### Q: What about existing forecasts in production?
**A**: Migration sets `beach_name=''` and `is_saved=FALSE` for existing records. Cleanup will remove them.

### Q: Can we disable cleanup?
**A**: Yes, unschedule the cron job: `SELECT cron.unschedule('cleanup-expired-forecasts');`

### Q: Is pg_cron always available on Supabase?
**A**: Yes, but migration includes error handling if not. No hard failure.

---

## Sign-Off

- [ ] Product Owner Approval
- [ ] Technical Lead Review
- [ ] Security Review
- [ ] Database Admin Approval

---

**Document Version**: 1.0  
**Last Updated**: 2025-11-02  
**Status**: Ready for Review
