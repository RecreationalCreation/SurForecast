-- Initialize PostgreSQL database for SurForecast
-- This script ensures the main database exists (as fallback)
-- Primary database creation is handled by POSTGRES_DB env var

-- Create 'surforecast' database if it doesn't exist (legacy support)
SELECT 'CREATE DATABASE surforecast'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'surforecast')\gexec
