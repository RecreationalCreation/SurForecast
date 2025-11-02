-- ============================================================================
-- Migration 002: Forecast Caching & Beach Resolution
-- ============================================================================
-- Date: 2025-11-02
-- Description:
--   - Add beach_name and is_saved columns to forecasts table
--   - Add triggers for automatic is_saved synchronization
--   - Add cleanup function for expired forecasts
--   - Schedule daily cleanup via pg_cron
--
-- Rationale:
--   - beach_name: Denormalized for fast queries without JOIN
--   - is_saved: Cached flag to avoid repeated saved_forecasts queries
--   - Triggers: Automatic sync when forecasts are saved/unsaved by users
--   - Cleanup: Remove expired cached forecasts daily at 00:00 UTC
--
-- Backward Compatibility:
--   - All changes are additive (new columns/functions)
--   - Existing queries continue to work
--   - Rollback: See bottom of file
-- ============================================================================

-- ============================================================================
-- STEP 1: Add new columns to forecasts table
-- ============================================================================

ALTER TABLE forecasts 
ADD COLUMN beach_name TEXT NOT NULL DEFAULT '';

COMMENT ON COLUMN forecasts.beach_name IS 
    'Denormalized beach name from beaches table for fast queries without JOIN';

ALTER TABLE forecasts 
ADD COLUMN is_saved BOOLEAN NOT NULL DEFAULT FALSE;

COMMENT ON COLUMN forecasts.is_saved IS 
    'Cached flag: TRUE if forecast exists in saved_forecasts table. Maintained automatically by triggers.';

-- ============================================================================
-- STEP 2: Create indexes for new columns
-- ============================================================================

CREATE INDEX idx_forecasts_beach_name ON forecasts(beach_name);
CREATE INDEX idx_forecasts_is_saved ON forecasts(is_saved);
CREATE INDEX idx_forecasts_unsaved_today ON forecasts(is_saved, created_at DESC)
    WHERE is_saved = FALSE;

-- ============================================================================
-- STEP 3: Create trigger functions for automatic is_saved synchronization
-- ============================================================================

-- Function: Mark forecast as saved when added to saved_forecasts
CREATE OR REPLACE FUNCTION mark_forecast_as_saved()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE forecasts
    SET is_saved = TRUE
    WHERE id = NEW.forecast_id;
    
    RAISE LOG '[TRIGGER] Forecast % marked as saved', NEW.forecast_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Function: Unmark forecast as saved when removed from saved_forecasts
-- (only if no other saved_forecasts reference this forecast)
CREATE OR REPLACE FUNCTION unmark_forecast_if_not_saved()
RETURNS TRIGGER AS $$
BEGIN
    -- Check if any other saved_forecasts reference this forecast_id
    IF NOT EXISTS (
        SELECT 1 FROM saved_forecasts WHERE forecast_id = OLD.forecast_id
    ) THEN
        UPDATE forecasts
        SET is_saved = FALSE
        WHERE id = OLD.forecast_id;
        
        RAISE LOG '[TRIGGER] Forecast % unmarked as saved', OLD.forecast_id;
    END IF;
    
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- STEP 4: Attach triggers to saved_forecasts table
-- ============================================================================

-- Trigger fires AFTER INSERT on saved_forecasts
CREATE TRIGGER trigger_mark_forecast_saved
    AFTER INSERT ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION mark_forecast_as_saved();

-- Trigger fires AFTER DELETE on saved_forecasts
CREATE TRIGGER trigger_unmark_forecast_unsaved
    AFTER DELETE ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION unmark_forecast_if_not_saved();

-- ============================================================================
-- STEP 5: Create cleanup function for expired forecasts
-- ============================================================================

CREATE OR REPLACE FUNCTION cleanup_expired_forecasts()
RETURNS TABLE(deleted_count INT) AS $$
DECLARE
    count INT;
BEGIN
    -- Delete forecasts that:
    -- 1. Are NOT saved by any user (is_saved = FALSE)
    -- 2. Were created BEFORE today (only comparing DATE, not time)
    DELETE FROM forecasts
    WHERE is_saved = FALSE
    AND DATE(created_at) < CURRENT_DATE;
    
    GET DIAGNOSTICS count = ROW_COUNT;
    
    RAISE LOG '[CLEANUP] Deleted % expired unsaved forecasts at %', count, NOW();
    
    RETURN QUERY SELECT count;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- STEP 6: Schedule cleanup job via pg_cron
-- ============================================================================

-- This will fail gracefully if pg_cron is not available
-- Schedule: Daily at 00:00 UTC (midnight)
DO $$
BEGIN
    PERFORM cron.schedule(
        'cleanup-expired-forecasts',      -- Unique job name
        '0 0 * * *',                      -- Cron expression: 00:00 UTC every day
        'SELECT cleanup_expired_forecasts()'
    );
    
    RAISE LOG '[SETUP] Cleanup job scheduled successfully';
EXCEPTION WHEN OTHERS THEN
    RAISE LOG '[SETUP] Could not schedule cleanup job (pg_cron may not be available): %', SQLERRM;
END $$;

-- ============================================================================
-- STEP 7: Add table and column comments for documentation
-- ============================================================================

COMMENT ON TABLE forecasts IS 
    'Wave and weather forecast data with caching support. Automatic cleanup removes old unsaved forecasts.';

-- ============================================================================
-- Verification queries (for manual testing)
-- ============================================================================

-- View scheduled jobs:
-- SELECT * FROM cron.job WHERE jobname = 'cleanup-expired-forecasts';

-- View recent cleanup executions:
-- SELECT * FROM cron.job_run_details 
-- WHERE job_name = 'cleanup-expired-forecasts'
-- ORDER BY start_time DESC LIMIT 10;

-- Check how many forecasts would be deleted today:
-- SELECT COUNT(*) as would_delete FROM forecasts
-- WHERE is_saved = FALSE
-- AND DATE(created_at) < CURRENT_DATE;

-- Check sync status (should show TRUE for saved forecasts):
-- SELECT f.id, f.beach_name, f.is_saved, COUNT(sf.id) as save_count
-- FROM forecasts f
-- LEFT JOIN saved_forecasts sf ON f.id = sf.forecast_id
-- GROUP BY f.id
-- ORDER BY f.created_at DESC LIMIT 20;

-- ============================================================================
-- ROLLBACK INSTRUCTIONS
-- ============================================================================
-- If this migration needs to be reverted, run:
/*

-- 1. Stop the cleanup job
SELECT cron.unschedule('cleanup-expired-forecasts');

-- 2. Drop triggers (in order)
DROP TRIGGER IF EXISTS trigger_unmark_forecast_unsaved ON saved_forecasts;
DROP TRIGGER IF EXISTS trigger_mark_forecast_saved ON saved_forecasts;

-- 3. Drop trigger functions
DROP FUNCTION IF EXISTS unmark_forecast_if_not_saved();
DROP FUNCTION IF EXISTS mark_forecast_as_saved();

-- 4. Drop cleanup function
DROP FUNCTION IF EXISTS cleanup_expired_forecasts();

-- 5. Drop indexes
DROP INDEX IF EXISTS idx_forecasts_unsaved_today;
DROP INDEX IF EXISTS idx_forecasts_is_saved;
DROP INDEX IF EXISTS idx_forecasts_beach_name;

-- 6. Remove columns
ALTER TABLE forecasts DROP COLUMN IF EXISTS is_saved;
ALTER TABLE forecasts DROP COLUMN IF EXISTS beach_name;

*/

-- ============================================================================
-- END OF MIGRATION 002
-- ============================================================================
