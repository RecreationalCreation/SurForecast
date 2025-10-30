-- SurForecast Migrations for Supabase
-- Execute this SQL in your Supabase SQL Editor

BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Migration: Initial schema - users, profiles, beaches, forecasts
CREATE TABLE beaches (
    name VARCHAR(255) NOT NULL, 
    country VARCHAR(100) NOT NULL, 
    region VARCHAR(100), 
    latitude FLOAT NOT NULL, 
    longitude FLOAT NOT NULL, 
    beach_facing_azimuth FLOAT, 
    description TEXT, 
    external_id VARCHAR(100), 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT uq_beaches_coords UNIQUE (latitude, longitude)
);

CREATE INDEX idx_beaches_coords ON beaches (latitude, longitude);
CREATE INDEX idx_beaches_country ON beaches (country);
CREATE INDEX idx_beaches_name ON beaches (name);
CREATE INDEX idx_beaches_region ON beaches (region);
CREATE INDEX ix_beaches_country ON beaches (country);
CREATE INDEX ix_beaches_external_id ON beaches (external_id);
CREATE INDEX ix_beaches_id ON beaches (id);
CREATE INDEX ix_beaches_name ON beaches (name);
CREATE INDEX ix_beaches_region ON beaches (region);

CREATE TABLE users (
    email VARCHAR(255) NOT NULL, 
    username VARCHAR(100) NOT NULL, 
    password_hash VARCHAR(255) NOT NULL, 
    is_active BOOLEAN NOT NULL, 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id)
);

CREATE INDEX idx_users_email ON users (email);
CREATE INDEX idx_users_username ON users (username);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_id ON users (id);
CREATE UNIQUE INDEX ix_users_username ON users (username);

CREATE TABLE forecasts (
    beach_id INTEGER NOT NULL, 
    forecast_time TIMESTAMP WITH TIME ZONE NOT NULL, 
    wave_height FLOAT NOT NULL, 
    wave_period FLOAT NOT NULL, 
    wave_direction FLOAT NOT NULL, 
    wind_speed FLOAT NOT NULL, 
    wind_direction FLOAT NOT NULL, 
    water_temperature FLOAT, 
    swell_height FLOAT, 
    wave_height_category VARCHAR(50) NOT NULL, 
    wave_period_category VARCHAR(50) NOT NULL, 
    wind_speed_category VARCHAR(50) NOT NULL, 
    wave_alignment VARCHAR(50) NOT NULL, 
    wind_alignment VARCHAR(50) NOT NULL, 
    base_score FLOAT NOT NULL, 
    personalization_factor FLOAT NOT NULL, 
    final_score FLOAT NOT NULL, 
    scoring_explanation TEXT, 
    raw_data TEXT, 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(beach_id) REFERENCES beaches (id) ON DELETE CASCADE
);

CREATE INDEX idx_forecasts_beach_time ON forecasts (beach_id, forecast_time);
CREATE INDEX idx_forecasts_final_score ON forecasts (final_score);
CREATE INDEX idx_forecasts_forecast_time ON forecasts (forecast_time);
CREATE INDEX ix_forecasts_id ON forecasts (id);

CREATE TABLE user_profiles (
    user_id INTEGER NOT NULL, 
    surf_style VARCHAR(50) NOT NULL, 
    skill_level VARCHAR(50) NOT NULL, 
    min_wave_height FLOAT NOT NULL, 
    max_wave_height FLOAT NOT NULL, 
    preferred_period VARCHAR(50) NOT NULL, 
    wind_tolerance VARCHAR(50) NOT NULL, 
    max_wind_speed FLOAT NOT NULL, 
    preferred_wave_type VARCHAR(100) NOT NULL, 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    UNIQUE (user_id)
);

CREATE INDEX idx_user_profiles_user_id ON user_profiles (user_id);
CREATE INDEX ix_user_profiles_id ON user_profiles (id);

INSERT INTO alembic_version (version_num) VALUES ('41b81d64b016');

-- Migration: Add personalization tables
CREATE TABLE chat_messages (
    user_id INTEGER NOT NULL, 
    message TEXT NOT NULL, 
    response TEXT NOT NULL, 
    beach_id INTEGER, 
    forecast_ids JSON, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    response_time_ms INTEGER, 
    id SERIAL NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(beach_id) REFERENCES beaches (id) ON DELETE SET NULL, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX idx_chat_messages_user_time ON chat_messages (user_id, created_at);
CREATE INDEX ix_chat_messages_id ON chat_messages (id);

CREATE TABLE favorite_beaches (
    user_id INTEGER NOT NULL, 
    beach_id INTEGER NOT NULL, 
    added_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    notification_enabled BOOLEAN NOT NULL, 
    notification_threshold INTEGER NOT NULL, 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(beach_id) REFERENCES beaches (id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_user_beach_favorite UNIQUE (user_id, beach_id)
);

CREATE INDEX idx_favorite_beaches_notifications ON favorite_beaches (notification_enabled, notification_threshold);
CREATE INDEX idx_favorite_beaches_user ON favorite_beaches (user_id);
CREATE INDEX ix_favorite_beaches_id ON favorite_beaches (id);

CREATE TABLE saved_forecasts (
    user_id INTEGER NOT NULL, 
    forecast_id INTEGER NOT NULL, 
    saved_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    notes TEXT, 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(forecast_id) REFERENCES forecasts (id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_user_saved_forecast UNIQUE (user_id, forecast_id)
);

CREATE INDEX idx_saved_forecasts_user ON saved_forecasts (user_id);
CREATE INDEX ix_saved_forecasts_id ON saved_forecasts (id);

CREATE TABLE user_forecast_scores (
    user_id INTEGER NOT NULL, 
    forecast_id INTEGER NOT NULL, 
    personalized_score FLOAT NOT NULL, 
    personalization_factor FLOAT NOT NULL, 
    score_breakdown JSON, 
    calculated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    id SERIAL NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(forecast_id) REFERENCES forecasts (id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_user_forecast_score UNIQUE (user_id, forecast_id)
);

CREATE INDEX idx_user_forecast_scores_forecast ON user_forecast_scores (forecast_id);
CREATE INDEX idx_user_forecast_scores_score ON user_forecast_scores (personalized_score);
CREATE INDEX idx_user_forecast_scores_user ON user_forecast_scores (user_id);
CREATE INDEX ix_user_forecast_scores_id ON user_forecast_scores (id);

ALTER TABLE forecasts ADD COLUMN valid_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE forecasts ADD COLUMN source VARCHAR(100) DEFAULT 'stormglass' NOT NULL;
ALTER TABLE forecasts ADD COLUMN swell_period FLOAT;
ALTER TABLE forecasts ADD COLUMN swell_direction FLOAT;
ALTER TABLE forecasts ADD COLUMN air_temperature FLOAT;
ALTER TABLE forecasts ADD COLUMN wind_quality VARCHAR(20);
ALTER TABLE forecasts ADD COLUMN crowd_level INTEGER;
ALTER TABLE forecasts ADD COLUMN is_persistent BOOLEAN DEFAULT '0' NOT NULL;

DROP INDEX idx_forecasts_final_score;
DROP INDEX idx_forecasts_forecast_time;
DROP INDEX idx_forecasts_beach_time;

CREATE INDEX idx_forecasts_beach_time ON forecasts (beach_id, valid_at);
CREATE INDEX idx_forecasts_persistent ON forecasts (is_persistent);
CREATE INDEX idx_forecasts_source ON forecasts (source);
CREATE INDEX idx_forecasts_valid_at ON forecasts (valid_at);

ALTER TABLE forecasts DROP COLUMN final_score;
ALTER TABLE forecasts DROP COLUMN personalization_factor;

ALTER TABLE user_profiles ADD COLUMN preferred_wave VARCHAR(20) DEFAULT 'MEDIUM' NOT NULL;
ALTER TABLE user_profiles ADD COLUMN preferred_time_of_day VARCHAR(20) DEFAULT 'ANY' NOT NULL;
ALTER TABLE user_profiles ADD COLUMN crowd_tolerance VARCHAR(20) DEFAULT 'MODERATE' NOT NULL;
ALTER TABLE user_profiles ADD COLUMN min_water_temperature FLOAT;

ALTER TABLE user_profiles DROP COLUMN preferred_period;

UPDATE alembic_version SET version_num='9c2cb41c0581' WHERE version_num = '41b81d64b016';

-- Migration: Simplify database models (remove scoring and favorite beaches)
UPDATE alembic_version SET version_num='b3c4d5e6f789' WHERE version_num = '9c2cb41c0581';

COMMIT;
