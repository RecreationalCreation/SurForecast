-- ============================================================================
-- Migration: V001 - Initial Schema (Base Database)
-- ============================================================================
-- Date: 31 de outubro de 2025
-- Description: Initial database schema for SurForecast v2.0
-- Author: AI Assistant
-- Status: BASE MIGRATION - Fresh start for Supabase
-- ============================================================================
-- This is the base/initial migration that creates all core tables and schemas.
-- All subsequent migrations will be additive/modificative.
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
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Composite index for common query patterns
CREATE INDEX idx_forecasts_beach_time ON forecasts(beach_id, forecast_time DESC);
CREATE INDEX idx_forecasts_time ON forecasts(forecast_time);
CREATE INDEX idx_forecasts_condition ON forecasts(condition);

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
COMMENT ON TABLE forecasts IS 'Wave and weather forecast data';
COMMENT ON TABLE saved_forecasts IS 'User bookmarked forecasts';
COMMENT ON TABLE chat_messages IS 'Chat history and conversation data';

COMMENT ON COLUMN forecasts.wave_height IS 'Wave height in meters';
COMMENT ON COLUMN forecasts.wave_period IS 'Wave period in seconds';
COMMENT ON COLUMN forecasts.wave_direction IS 'Wave direction in degrees (0-360)';
COMMENT ON COLUMN forecasts.wind_speed IS 'Wind speed in km/h';
COMMENT ON COLUMN forecasts.wind_direction IS 'Wind direction in degrees (0-360)';
COMMENT ON COLUMN forecasts.temperature IS 'Temperature in Celsius';
COMMENT ON COLUMN forecasts.tide_height IS 'Tide height in meters';
COMMENT ON COLUMN beaches.orientation IS 'Beach orientation/facing direction in degrees (0-360)';
COMMENT ON COLUMN user_profiles.preferred_region IS 'User preferred region for forecast recommendations';

-- ============================================================================
-- END OF MIGRATION V001
-- ============================================================================
