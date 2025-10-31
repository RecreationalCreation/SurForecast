-- ============================================================================
-- Migration 002: Add User Profiles and Personalization
-- ============================================================================
-- Description: Adicionar tabelas de perfil de usuário e preferências
-- Date: 31 de outubro de 2025
-- ============================================================================

BEGIN;

-- ============================================================================
-- USER PROFILES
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

CREATE INDEX IF NOT EXISTS idx_user_profiles_user_id ON user_profiles(user_id);

-- ============================================================================
-- USER PREFERENCES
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

CREATE INDEX IF NOT EXISTS idx_user_preferences_user_id ON user_preferences(user_id);

-- ============================================================================
-- SAVED FORECASTS
-- ============================================================================

CREATE TABLE IF NOT EXISTS saved_forecasts (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    beach_id INT NOT NULL REFERENCES beaches(id) ON DELETE CASCADE,
    forecast_id INT NOT NULL REFERENCES forecasts(id) ON DELETE CASCADE,
    notes TEXT,
    saved_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_saved_forecasts_user ON saved_forecasts(user_id);
CREATE INDEX IF NOT EXISTS idx_saved_forecasts_beach ON saved_forecasts(beach_id);
CREATE UNIQUE INDEX IF NOT EXISTS idx_saved_forecasts_unique ON saved_forecasts(user_id, forecast_id);

-- ============================================================================
-- TRIGGERS
-- ============================================================================

CREATE TRIGGER IF NOT EXISTS update_user_profiles_updated_at
    BEFORE UPDATE ON user_profiles
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER IF NOT EXISTS update_user_preferences_updated_at
    BEFORE UPDATE ON user_preferences
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

COMMIT;
