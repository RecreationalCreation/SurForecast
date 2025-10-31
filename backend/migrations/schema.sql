-- ============================================================================
-- SurForecast Database Schema (Supabase PostgreSQL)
-- ============================================================================
-- This is a snapshot of the current database schema.
-- 
-- Generated: 31 de outubro de 2025
-- 
-- To regenerate this file after schema changes:
--   python scripts/dump_supabase_schema.py
--
-- ============================================================================

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

CREATE TYPE user_role AS ENUM ('admin', 'user', 'guest');
CREATE TYPE forecast_condition AS ENUM ('poor', 'fair', 'good', 'excellent');

-- ============================================================================
-- USERS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS users (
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

-- ============================================================================
-- USER PROFILES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS user_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    bio TEXT,
    avatar_url TEXT,
    skill_level TEXT CHECK (skill_level IN ('beginner', 'intermediate', 'advanced')),
    preferred_wind_direction TEXT,
    preferred_wave_height_min FLOAT DEFAULT 0.5,
    preferred_wave_height_max FLOAT DEFAULT 2.5,
    preferred_time_window TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_user_profiles_user_id ON user_profiles(user_id);

-- ============================================================================
-- BEACHES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS beaches (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    orientation FLOAT,
    country TEXT,
    region TEXT,
    best_season TEXT,
    difficulty_level TEXT CHECK (difficulty_level IN ('beginner', 'intermediate', 'advanced')),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_beaches_location ON beaches(latitude, longitude);
CREATE INDEX idx_beaches_name ON beaches(name);

-- ============================================================================
-- FORECASTS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS forecasts (
    id SERIAL PRIMARY KEY,
    beach_id INT NOT NULL REFERENCES beaches(id) ON DELETE CASCADE,
    wave_height FLOAT NOT NULL,
    wave_period FLOAT,
    wind_speed FLOAT,
    wind_direction FLOAT,
    wave_direction FLOAT,
    condition forecast_condition,
    forecast_time TIMESTAMP WITH TIME ZONE NOT NULL,
    tide_height FLOAT,
    temperature FLOAT,
    swell_direction FLOAT,
    swell_height FLOAT,
    data_source TEXT DEFAULT 'stormglass',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_forecasts_beach_time ON forecasts(beach_id, forecast_time);
CREATE INDEX idx_forecasts_time ON forecasts(forecast_time);

-- ============================================================================
-- SAVED FORECASTS TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS saved_forecasts (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    beach_id INT NOT NULL REFERENCES beaches(id) ON DELETE CASCADE,
    forecast_id INT NOT NULL REFERENCES forecasts(id) ON DELETE CASCADE,
    notes TEXT,
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_saved_forecasts_user ON saved_forecasts(user_id);
CREATE INDEX idx_saved_forecasts_beach ON saved_forecasts(beach_id);
CREATE UNIQUE INDEX idx_saved_forecasts_unique ON saved_forecasts(user_id, forecast_id);

-- ============================================================================
-- USER PERSONALIZATION TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS user_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    favorite_beaches TEXT[] DEFAULT ARRAY[]::TEXT[],
    preferred_conditions TEXT[] DEFAULT ARRAY[]::TEXT[],
    notification_frequency TEXT DEFAULT 'daily',
    email_notifications BOOLEAN DEFAULT true,
    push_notifications BOOLEAN DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_user_preferences_user_id ON user_preferences(user_id);

-- ============================================================================
-- CHAT MESSAGES TABLE
-- ============================================================================

CREATE TABLE IF NOT EXISTS chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    message_text TEXT NOT NULL,
    response_text TEXT,
    beach_id INT REFERENCES beaches(id) ON DELETE SET NULL,
    used_location JSONB,
    used_date TEXT,
    orientation JSONB,
    best_windows JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_chat_messages_user ON chat_messages(user_id);
CREATE INDEX idx_chat_messages_beach ON chat_messages(beach_id);

-- ============================================================================
-- ROW LEVEL SECURITY (RLS) POLICIES
-- ============================================================================

-- Enable RLS
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_preferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE saved_forecasts ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_messages ENABLE ROW LEVEL SECURITY;

-- Users can only view their own profile
CREATE POLICY "Users can view own profile"
    ON users FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can view own preferences"
    ON user_preferences FOR SELECT
    USING (auth.uid() = user_id);

-- Public can view beaches
CREATE POLICY "Beaches are public"
    ON beaches FOR SELECT
    USING (true);

-- Public can view forecasts
CREATE POLICY "Forecasts are public"
    ON forecasts FOR SELECT
    USING (true);

-- ============================================================================
-- TRIGGERS (Optional: Update updated_at timestamp)
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for users
CREATE TRIGGER update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for user_profiles
CREATE TRIGGER update_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for user_preferences
CREATE TRIGGER update_user_preferences_updated_at
    BEFORE UPDATE ON user_preferences
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for beaches
CREATE TRIGGER update_beaches_updated_at
    BEFORE UPDATE ON beaches
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Trigger for forecasts
CREATE TRIGGER update_forecasts_updated_at
    BEFORE UPDATE ON forecasts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- VIEWS (Optional: Useful queries)
-- ============================================================================

-- Vista: Forecasts com informações de praia
CREATE OR REPLACE VIEW forecasts_with_beach AS
SELECT 
    f.id,
    f.beach_id,
    b.name as beach_name,
    b.latitude,
    b.longitude,
    f.wave_height,
    f.wave_period,
    f.wind_speed,
    f.wind_direction,
    f.forecast_time,
    f.condition,
    f.created_at
FROM forecasts f
JOIN beaches b ON f.beach_id = b.id;

-- ============================================================================
-- END OF SCHEMA
-- ============================================================================
