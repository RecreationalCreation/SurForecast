-- ============================================================================
-- Migration 001: Initial Schema
-- ============================================================================
-- Description: Criar schema inicial com tabelas de usuários, praias e previsões
-- Date: 31 de outubro de 2025
-- ============================================================================

BEGIN;

-- ============================================================================
-- ENUM TYPES
-- ============================================================================

CREATE TYPE IF NOT EXISTS user_role AS ENUM ('admin', 'user', 'guest');
CREATE TYPE IF NOT EXISTS forecast_condition AS ENUM ('poor', 'fair', 'good', 'excellent');

-- ============================================================================
-- USERS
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

CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);

-- ============================================================================
-- BEACHES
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

CREATE INDEX IF NOT EXISTS idx_beaches_location ON beaches(latitude, longitude);
CREATE INDEX IF NOT EXISTS idx_beaches_name ON beaches(name);

-- ============================================================================
-- FORECASTS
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

CREATE INDEX IF NOT EXISTS idx_forecasts_beach_time ON forecasts(beach_id, forecast_time);
CREATE INDEX IF NOT EXISTS idx_forecasts_time ON forecasts(forecast_time);

-- ============================================================================
-- TRIGGERS
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER IF NOT EXISTS update_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER IF NOT EXISTS update_beaches_updated_at
    BEFORE UPDATE ON beaches
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER IF NOT EXISTS update_forecasts_updated_at
    BEFORE UPDATE ON forecasts
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

COMMIT;
