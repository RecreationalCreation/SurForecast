-- ============================================================================
-- SurForecast Database Schema v2.0 (Supabase PostgreSQL)
-- ============================================================================
-- Fresh start for new Supabase project with forecast caching support
-- 
-- Generated: 31 de outubro de 2025
-- Updated: 5 de novembro de 2025 (incorporadas migrations 1 e 2)
-- 
-- Key improvements from v1:
-- - Removed redundant user_preferences table
-- - Optimized forecasts (removed swell_* fields)
-- - Added sport_wind_preference ENUM
-- - Complete RLS security policies
-- - Auto-update triggers for audit trail
-- - Forecast caching with automatic is_saved synchronization (v1.1)
-- - Beach name denormalization for fast queries (v1.1)
-- - Automatic cleanup of expired forecasts (v1.1)
--
-- ============================================================================

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

CREATE TYPE user_role AS ENUM ('admin', 'user', 'guest');
CREATE TYPE forecast_condition AS ENUM ('poor', 'fair', 'good', 'excellent');
CREATE TYPE sport_wind_preference AS ENUM ('windy_sports', 'non_windy_sports', 'both');
CREATE TYPE skill_level_enum AS ENUM ('beginner', 'intermediate', 'advanced');
CREATE TYPE difficulty_enum AS ENUM ('beginner', 'intermediate', 'advanced');

-- ============================================================================
-- USERS TABLE
-- ============================================================================
-- Core user authentication and metadata
-- Synced with Supabase auth.users

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE NOT NULL,
    username TEXT UNIQUE,
    full_name TEXT,
    role user_role DEFAULT 'user',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_role ON users(role);

-- ============================================================================
-- USER PROFILES TABLE
-- ============================================================================
-- User preference settings for forecasting recommendations
-- One profile per user (1:1 relationship)

CREATE TABLE user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT,
    skill_level skill_level_enum DEFAULT 'beginner',
    
    -- Wind preference for sports
    wind_preference sport_wind_preference DEFAULT 'both',
    
    -- Wave height preferences (in meters)
    preferred_wave_height_min FLOAT DEFAULT 0.5,
    preferred_wave_height_max FLOAT DEFAULT 2.5,
    
    -- User's preferred region for forecasts
    preferred_region TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);
CREATE INDEX idx_user_profiles_skill ON user_profiles(skill_level);
CREATE INDEX idx_user_profiles_region ON user_profiles(preferred_region);

-- ============================================================================
-- BEACHES TABLE
-- ============================================================================
-- Surf spot information with geographic data

CREATE TABLE beaches (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    
    -- Wave direction the beach faces (in degrees: 0-360)
    orientation FLOAT,
    
    country TEXT,
    region TEXT,
    best_season TEXT,
    difficulty_level difficulty_enum,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_beaches_location ON beaches(latitude, longitude);
CREATE INDEX idx_beaches_name ON beaches(name);
CREATE INDEX idx_beaches_country ON beaches(country);
CREATE INDEX idx_beaches_difficulty ON beaches(difficulty_level);

-- ============================================================================
-- FORECASTS TABLE
-- ============================================================================
-- Wave and weather forecasts for each beach
-- Data aggregated from external source (StormGlass)
-- Includes caching support for saved forecasts and automatic cleanup

CREATE TABLE forecasts (
    id SERIAL PRIMARY KEY,
    beach_id INT NOT NULL REFERENCES beaches(id) ON DELETE CASCADE,
    
    -- Wave data (in meters for height, seconds for period)
    wave_height FLOAT NOT NULL,
    wave_period FLOAT NOT NULL,
    wave_direction FLOAT NOT NULL,
    
    -- Wind data
    wind_speed FLOAT NOT NULL,
    wind_direction FLOAT NOT NULL,
    
    -- General weather
    temperature FLOAT,
    tide_height FLOAT,
    
    -- Forecast assessment
    condition forecast_condition,
    
    -- Temporal data
    forecast_time TIMESTAMP WITH TIME ZONE NOT NULL,
    data_source TEXT DEFAULT 'stormglass',
    
    -- Caching columns (v1.1)
    beach_name TEXT NOT NULL DEFAULT '',
    is_saved BOOLEAN NOT NULL DEFAULT FALSE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Composite index for common query patterns
CREATE INDEX idx_forecasts_beach_time ON forecasts(beach_id, forecast_time DESC);
CREATE INDEX idx_forecasts_time ON forecasts(forecast_time);
CREATE INDEX idx_forecasts_condition ON forecasts(condition);

-- Indexes for caching columns (v1.1)
CREATE INDEX idx_forecasts_beach_name ON forecasts(beach_name);
CREATE INDEX idx_forecasts_is_saved ON forecasts(is_saved);
CREATE INDEX idx_forecasts_unsaved_today ON forecasts(is_saved, created_at DESC)
    WHERE is_saved = FALSE;

-- ============================================================================
-- SAVED FORECASTS TABLE
-- ============================================================================
-- User's bookmarked forecasts for personal tracking

CREATE TABLE saved_forecasts (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    beach_id INT NOT NULL REFERENCES beaches(id) ON DELETE CASCADE,
    forecast_id INT NOT NULL REFERENCES forecasts(id) ON DELETE CASCADE,
    
    notes TEXT,
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_saved_forecasts_user ON saved_forecasts(user_id);
CREATE INDEX idx_saved_forecasts_beach ON saved_forecasts(beach_id);
CREATE INDEX idx_saved_forecasts_time ON saved_forecasts(saved_at DESC);

-- Prevent duplicate saves of same forecast by same user
CREATE UNIQUE INDEX idx_saved_forecasts_unique ON saved_forecasts(user_id, forecast_id);

-- ============================================================================
-- CHAT MESSAGES TABLE
-- ============================================================================
-- Store chat interactions for conversation history and analysis

CREATE TABLE chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    message_text TEXT NOT NULL,
    response_text TEXT,
    
    -- Context data
    beach_id INT REFERENCES beaches(id) ON DELETE SET NULL,
    used_location JSONB,
    used_date TEXT,
    orientation JSONB,
    best_windows JSONB,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_chat_messages_user ON chat_messages(user_id);
CREATE INDEX idx_chat_messages_beach ON chat_messages(beach_id);
CREATE INDEX idx_chat_messages_time ON chat_messages(created_at DESC);

-- ============================================================================
-- AUTO-UPDATE TRIGGERS
-- ============================================================================
-- Automatically updates 'updated_at' column on record modifications
-- Provides audit trail capability without application logic

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for users table
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for user_profiles table
CREATE TRIGGER update_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for beaches table
CREATE TRIGGER update_beaches_updated_at
    BEFORE UPDATE ON beaches
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for forecasts table
CREATE TRIGGER update_forecasts_updated_at
    BEFORE UPDATE ON forecasts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- TRIGGER FUNCTIONS FOR FORECAST CACHING (v1.1)
-- ============================================================================
-- Automatically synchronize is_saved flag when forecasts are saved/unsaved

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

-- Trigger: fires AFTER INSERT on saved_forecasts
CREATE TRIGGER trigger_mark_forecast_saved
    AFTER INSERT ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION mark_forecast_as_saved();

-- Trigger: fires AFTER DELETE on saved_forecasts
CREATE TRIGGER trigger_unmark_forecast_unsaved
    AFTER DELETE ON saved_forecasts
    FOR EACH ROW
    EXECUTE FUNCTION unmark_forecast_if_not_saved();

-- ============================================================================
-- CLEANUP FUNCTION FOR EXPIRED FORECASTS (v1.1)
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
-- ROW LEVEL SECURITY (RLS) POLICIES
-- ============================================================================
-- Enable RLS on all user-facing tables

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE saved_forecasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;

-- ============================================================================
-- USERS POLICIES
-- ============================================================================

-- Users can view their own profile only
CREATE POLICY "Users can view own profile"
    ON users FOR SELECT
    USING (auth.uid() = id);

-- Users can update their own profile
CREATE POLICY "Users can update own profile"
    ON users FOR UPDATE
    USING (auth.uid() = id);

-- Admins can view all users
CREATE POLICY "Admins can view all users"
    ON users FOR SELECT
    USING (role = 'admin');

-- ============================================================================
-- USER PROFILES POLICIES
-- ============================================================================

-- Users can view their own profile
CREATE POLICY "Users can view own user profile"
    ON user_profiles FOR SELECT
    USING (auth.uid() = user_id);

-- Users can update their own profile
CREATE POLICY "Users can update own user profile"
    ON user_profiles FOR UPDATE
    USING (auth.uid() = user_id);

-- Users can insert their own profile
CREATE POLICY "Users can insert own user profile"
    ON user_profiles FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- ============================================================================
-- BEACHES POLICIES
-- ============================================================================

-- Beaches are public (anyone can view)
CREATE POLICY "Beaches are public"
    ON beaches FOR SELECT
    USING (true);

-- Only admins can insert beaches
CREATE POLICY "Only admins can insert beaches"
    ON beaches FOR INSERT
    WITH CHECK (auth.uid() IN (
        SELECT id FROM users WHERE role = 'admin'
    ));

-- Only admins can update beaches
CREATE POLICY "Only admins can update beaches"
    ON beaches FOR UPDATE
    USING (auth.uid() IN (
        SELECT id FROM users WHERE role = 'admin'
    ));

-- ============================================================================
-- FORECASTS POLICIES
-- ============================================================================

-- Forecasts are public (anyone can view)
CREATE POLICY "Forecasts are public"
    ON forecasts FOR SELECT
    USING (true);

-- Only admins can insert forecasts
CREATE POLICY "Only admins can insert forecasts"
    ON forecasts FOR INSERT
    WITH CHECK (auth.uid() IN (
        SELECT id FROM users WHERE role = 'admin'
    ));

-- Only admins can update forecasts
CREATE POLICY "Only admins can update forecasts"
    ON forecasts FOR UPDATE
    USING (auth.uid() IN (
        SELECT id FROM users WHERE role = 'admin'
    ));

-- ============================================================================
-- SAVED FORECASTS POLICIES
-- ============================================================================

-- Users can only view their own saved forecasts
CREATE POLICY "Users can view own saved forecasts"
    ON saved_forecasts FOR SELECT
    USING (auth.uid() = user_id);

-- Users can only insert their own saved forecasts
CREATE POLICY "Users can insert own saved forecasts"
    ON saved_forecasts FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- Users can only delete their own saved forecasts
CREATE POLICY "Users can delete own saved forecasts"
    ON saved_forecasts FOR DELETE
    USING (auth.uid() = user_id);

-- ============================================================================
-- CHAT MESSAGES POLICIES
-- ============================================================================

-- Users can only view their own messages
CREATE POLICY "Users can view own chat messages"
    ON chat_messages FOR SELECT
    USING (auth.uid() = user_id);

-- Users can insert their own messages
CREATE POLICY "Users can insert own chat messages"
    ON chat_messages FOR INSERT
    WITH CHECK (auth.uid() = user_id);

-- Users can delete their own messages
CREATE POLICY "Users can delete own chat messages"
    ON chat_messages FOR DELETE
    USING (auth.uid() = user_id);

-- ============================================================================
-- COMMENTS (Documentation)
-- ============================================================================

COMMENT ON TABLE users IS 'Core user authentication table';
COMMENT ON TABLE user_profiles IS 'User preferences and profile data, including regional preferences';
COMMENT ON TABLE beaches IS 'Surf spot locations and metadata';
COMMENT ON TABLE forecasts IS 'Wave and weather forecast data with caching support. Automatic cleanup removes old unsaved forecasts.';
COMMENT ON TABLE saved_forecasts IS 'User bookmarked forecasts';
COMMENT ON TABLE chat_messages IS 'Chat history and conversation data';

COMMENT ON COLUMN forecasts.wave_height IS 'Wave height in meters';
COMMENT ON COLUMN forecasts.wave_period IS 'Wave period in seconds';
COMMENT ON COLUMN forecasts.wave_direction IS 'Wave direction in degrees (0-360)';
COMMENT ON COLUMN forecasts.wind_speed IS 'Wind speed in km/h';
COMMENT ON COLUMN forecasts.wind_direction IS 'Wind direction in degrees (0-360)';
COMMENT ON COLUMN forecasts.temperature IS 'Temperature in Celsius';
COMMENT ON COLUMN forecasts.tide_height IS 'Tide height in meters';
COMMENT ON COLUMN forecasts.beach_name IS 'Denormalized beach name from beaches table for fast queries without JOIN (v1.1)';
COMMENT ON COLUMN forecasts.is_saved IS 'Cached flag: TRUE if forecast exists in saved_forecasts table. Maintained automatically by triggers (v1.1)';
COMMENT ON COLUMN beaches.orientation IS 'Beach orientation/facing direction in degrees (0-360)';
COMMENT ON COLUMN user_profiles.preferred_region IS 'User preferred region for forecast recommendations';

-- ============================================================================
-- END OF SCHEMA v2.0
-- ============================================================================
