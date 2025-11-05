-- Migration: 003_auth_and_user_endpoints.sql
-- Date: 2025-11-05
-- Description: Creates tables for saved forecasts, user preferences, and usage tracking
-- Status: Ready for Supabase SQL Editor

-- ============================================================================
-- TABLE: saved_forecasts
-- ============================================================================
-- Stores user-saved forecast snapshots for quick reference

CREATE TABLE IF NOT EXISTS saved_forecasts (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    beach_id VARCHAR(255) NOT NULL,
    beach_name VARCHAR(255) NOT NULL,
    wave_height FLOAT,
    wind_speed FLOAT,
    temperature FLOAT,
    forecast_date TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index for fast lookups by user
CREATE INDEX IF NOT EXISTS idx_saved_forecasts_user_id ON saved_forecasts(user_id);

-- Create index for ordering by creation date
CREATE INDEX IF NOT EXISTS idx_saved_forecasts_created_at ON saved_forecasts(user_id, created_at DESC);

-- Enable RLS for saved_forecasts
ALTER TABLE saved_forecasts ENABLE ROW LEVEL SECURITY;

-- RLS Policy: Users can only see their own saved forecasts
CREATE POLICY "Users can view own saved forecasts" 
    ON saved_forecasts FOR SELECT 
    USING (auth.uid() = user_id);

-- RLS Policy: Users can only insert their own saved forecasts
CREATE POLICY "Users can insert own saved forecasts" 
    ON saved_forecasts FOR INSERT 
    WITH CHECK (auth.uid() = user_id);

-- RLS Policy: Users can only delete their own saved forecasts
CREATE POLICY "Users can delete own saved forecasts" 
    ON saved_forecasts FOR DELETE 
    USING (auth.uid() = user_id);

-- ============================================================================
-- TABLE: user_preferences
-- ============================================================================
-- Stores AI personalization preferences for each user

CREATE TABLE IF NOT EXISTS user_preferences (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID UNIQUE NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    
    -- Skill level for AI recommendations
    skill_level VARCHAR(50) DEFAULT 'beginner',
    CHECK (skill_level IN ('beginner', 'intermediate', 'advanced')),
    
    -- Wind preference for AI recommendations
    wind_preference VARCHAR(50) DEFAULT 'non-windy',
    CHECK (wind_preference IN ('windy', 'non-windy')),
    
    -- Wave height preferences (in meters)
    wave_height_min FLOAT DEFAULT 0.5,
    wave_height_max FLOAT DEFAULT 2.5,
    
    -- Preferred region for searches
    preferred_region VARCHAR(255) DEFAULT 'Lisbon, Portugal',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create index for fast lookups by user
CREATE INDEX IF NOT EXISTS idx_user_preferences_user_id ON user_preferences(user_id);

-- Enable RLS for user_preferences
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;

-- RLS Policy: Users can only see their own preferences
CREATE POLICY "Users can view own preferences" 
    ON user_preferences FOR SELECT 
    USING (auth.uid() = user_id);

-- RLS Policy: Users can only update their own preferences
CREATE POLICY "Users can update own preferences" 
    ON user_preferences FOR UPDATE 
    USING (auth.uid() = user_id);

-- RLS Policy: Users can only insert their own preferences
CREATE POLICY "Users can insert own preferences" 
    ON user_preferences FOR INSERT 
    WITH CHECK (auth.uid() = user_id);

-- ============================================================================
-- TABLE: usage_logs
-- ============================================================================
-- Tracks API usage for rate limiting and analytics

CREATE TABLE IF NOT EXISTS usage_logs (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE,
    endpoint VARCHAR(255) NOT NULL,
    method VARCHAR(10) NOT NULL,
    status_code INT,
    response_time_ms INT,
    ip_address VARCHAR(45),
    user_agent TEXT,
    month_year VARCHAR(7) NOT NULL, -- Format: YYYY-MM for easy querying
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_usage_logs_user_id_month ON usage_logs(user_id, month_year);
CREATE INDEX IF NOT EXISTS idx_usage_logs_created_at ON usage_logs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_usage_logs_endpoint ON usage_logs(endpoint);

-- Enable RLS for usage_logs
ALTER TABLE usage_logs ENABLE ROW LEVEL SECURITY;

-- RLS Policy: Users can only see their own logs
CREATE POLICY "Users can view own usage logs" 
    ON usage_logs FOR SELECT 
    USING (auth.uid() = user_id);

-- ============================================================================
-- VIEW: user_monthly_stats
-- ============================================================================
-- Quick view of user statistics for current month

CREATE OR REPLACE VIEW user_monthly_stats AS
SELECT 
    u.id as user_id,
    COUNT(DISTINCT sf.id) as saved_forecasts_count,
    COUNT(DISTINCT ul.id) as requests_used,
    MAX(ul.created_at) as last_request_at
FROM 
    auth.users u
LEFT JOIN saved_forecasts sf ON u.id = sf.user_id
LEFT JOIN usage_logs ul ON u.id = ul.user_id 
    AND TO_CHAR(ul.created_at, 'YYYY-MM') = TO_CHAR(NOW(), 'YYYY-MM')
GROUP BY u.id;

-- ============================================================================
-- TRIGGERS for updated_at fields
-- ============================================================================

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for saved_forecasts
CREATE TRIGGER trigger_saved_forecasts_updated_at
    BEFORE UPDATE ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for user_preferences
CREATE TRIGGER trigger_user_preferences_updated_at
    BEFORE UPDATE ON user_preferences
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- FUNCTIONS for common operations
-- ============================================================================

-- Function to get user statistics for current month
CREATE OR REPLACE FUNCTION get_user_monthly_stats(p_user_id UUID)
RETURNS TABLE (
    saved_forecasts_count BIGINT,
    requests_used BIGINT,
    requests_limit INT,
    plan VARCHAR(50)
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        COUNT(DISTINCT sf.id)::BIGINT,
        COUNT(DISTINCT ul.id)::BIGINT,
        500::INT, -- Default free plan limit
        'free'::VARCHAR(50)
    FROM 
        auth.users u
    LEFT JOIN saved_forecasts sf ON u.id = sf.user_id
    LEFT JOIN usage_logs ul ON u.id = ul.user_id 
        AND TO_CHAR(ul.created_at, 'YYYY-MM') = TO_CHAR(NOW(), 'YYYY-MM')
    WHERE u.id = p_user_id;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- GRANTS for service role
-- ============================================================================
-- Allow backend to read/write to all new tables

GRANT ALL ON saved_forecasts TO service_role;
GRANT ALL ON user_preferences TO service_role;
GRANT ALL ON usage_logs TO service_role;
GRANT ALL ON user_monthly_stats TO service_role;

-- ============================================================================
-- Documentation
-- ============================================================================
-- 
-- How to apply this migration:
-- 
-- 1. Go to Supabase Dashboard → SQL Editor
-- 2. Create a new query
-- 3. Copy and paste this entire file
-- 4. Click "Run"
-- 
-- The migration will:
-- - Create 3 new tables (saved_forecasts, user_preferences, usage_logs)
-- - Create 1 view (user_monthly_stats)
-- - Set up Row Level Security (RLS) policies
-- - Create indexes for performance
-- - Create triggers for updated_at timestamps
-- 
-- Rollback (if needed):
-- 
-- DROP TABLE IF EXISTS usage_logs CASCADE;
-- DROP TABLE IF EXISTS user_preferences CASCADE;
-- DROP TABLE IF EXISTS saved_forecasts CASCADE;
-- DROP VIEW IF EXISTS user_monthly_stats;
-- DROP FUNCTION IF EXISTS update_updated_at_column();
-- DROP FUNCTION IF EXISTS get_user_monthly_stats(UUID);
--

