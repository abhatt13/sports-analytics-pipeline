-- ================================
-- Sports Analytics Pipeline
-- Schema Creation Script
-- ================================

-- Create schemas for data pipeline layers
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS features;
CREATE SCHEMA IF NOT EXISTS marts;
CREATE SCHEMA IF NOT EXISTS ml;

-- Add schema descriptions
COMMENT ON SCHEMA raw IS 'Raw data from external sources (APIs, web scraping)';
COMMENT ON SCHEMA staging IS 'Cleaned and deduplicated data from raw layer';
COMMENT ON SCHEMA core IS 'Core business entities (facts and dimensions)';
COMMENT ON SCHEMA features IS 'Feature engineering for analytics and ML';
COMMENT ON SCHEMA marts IS 'Business-ready analytics tables';
COMMENT ON SCHEMA ml IS 'Machine learning model outputs and predictions';

-- Grant permissions
GRANT USAGE ON SCHEMA raw TO sports_analytics;
GRANT USAGE ON SCHEMA staging TO sports_analytics;
GRANT USAGE ON SCHEMA core TO sports_analytics;
GRANT USAGE ON SCHEMA features TO sports_analytics;
GRANT USAGE ON SCHEMA marts TO sports_analytics;
GRANT USAGE ON SCHEMA ml TO sports_analytics;

GRANT ALL ON ALL TABLES IN SCHEMA raw TO sports_analytics;
GRANT ALL ON ALL TABLES IN SCHEMA staging TO sports_analytics;
GRANT ALL ON ALL TABLES IN SCHEMA core TO sports_analytics;
GRANT ALL ON ALL TABLES IN SCHEMA features TO sports_analytics;
GRANT ALL ON ALL TABLES IN SCHEMA marts TO sports_analytics;
GRANT ALL ON ALL TABLES IN SCHEMA ml TO sports_analytics;

-- Set default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA raw GRANT ALL ON TABLES TO sports_analytics;
ALTER DEFAULT PRIVILEGES IN SCHEMA staging GRANT ALL ON TABLES TO sports_analytics;
ALTER DEFAULT PRIVILEGES IN SCHEMA core GRANT ALL ON TABLES TO sports_analytics;
ALTER DEFAULT PRIVILEGES IN SCHEMA features GRANT ALL ON TABLES TO sports_analytics;
ALTER DEFAULT PRIVILEGES IN SCHEMA marts GRANT ALL ON TABLES TO sports_analytics;
ALTER DEFAULT PRIVILEGES IN SCHEMA ml GRANT ALL ON TABLES TO sports_analytics;

-- Create Dagster schema for orchestration metadata
CREATE SCHEMA IF NOT EXISTS dagster;
GRANT USAGE ON SCHEMA dagster TO sports_analytics;
GRANT ALL ON ALL TABLES IN SCHEMA dagster TO sports_analytics;
ALTER DEFAULT PRIVILEGES IN SCHEMA dagster GRANT ALL ON TABLES TO sports_analytics;

COMMENT ON SCHEMA dagster IS 'Dagster orchestration metadata';
