-- ================================
-- Sports Analytics Pipeline
-- Index Creation for Performance
-- ================================

-- ================================
-- TICKET PRICES INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_ticket_prices_event_date
    ON raw.ticket_prices(event_date);

CREATE INDEX IF NOT EXISTS idx_ticket_prices_team_name
    ON raw.ticket_prices(team_name);

CREATE INDEX IF NOT EXISTS idx_ticket_prices_event_id
    ON raw.ticket_prices(event_id);

CREATE INDEX IF NOT EXISTS idx_ticket_prices_extracted_at
    ON raw.ticket_prices(extracted_at DESC);

-- GIN index for JSONB queries
CREATE INDEX IF NOT EXISTS idx_ticket_prices_raw_json
    ON raw.ticket_prices USING GIN(raw_json);

-- ================================
-- GAME ATTENDANCE INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_attendance_game_date
    ON raw.game_attendance(game_date);

CREATE INDEX IF NOT EXISTS idx_attendance_team_name
    ON raw.game_attendance(team_name);

CREATE INDEX IF NOT EXISTS idx_attendance_season
    ON raw.game_attendance(season);

CREATE INDEX IF NOT EXISTS idx_attendance_game_id
    ON raw.game_attendance(game_id);

-- ================================
-- WEATHER DATA INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_weather_location_date
    ON raw.weather_data(location_name, weather_date);

CREATE INDEX IF NOT EXISTS idx_weather_date
    ON raw.weather_data(weather_date);

CREATE INDEX IF NOT EXISTS idx_weather_location
    ON raw.weather_data(location_name);

-- ================================
-- REDDIT POSTS INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_reddit_posts_created
    ON raw.reddit_posts(created_utc DESC);

CREATE INDEX IF NOT EXISTS idx_reddit_posts_subreddit
    ON raw.reddit_posts(subreddit);

CREATE INDEX IF NOT EXISTS idx_reddit_posts_team
    ON raw.reddit_posts(team_mentioned);

CREATE INDEX IF NOT EXISTS idx_reddit_posts_score
    ON raw.reddit_posts(score DESC);

-- Full-text search index for title and body
CREATE INDEX IF NOT EXISTS idx_reddit_posts_text_search
    ON raw.reddit_posts USING GIN(to_tsvector('english', title || ' ' || COALESCE(body, '')));

-- ================================
-- REDDIT COMMENTS INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_reddit_comments_post
    ON raw.reddit_comments(post_id);

CREATE INDEX IF NOT EXISTS idx_reddit_comments_created
    ON raw.reddit_comments(created_utc DESC);

-- ================================
-- TWITTER TWEETS INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_twitter_created
    ON raw.twitter_tweets(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_twitter_team
    ON raw.twitter_tweets(team_mentioned);

CREATE INDEX IF NOT EXISTS idx_twitter_author
    ON raw.twitter_tweets(author_username);

-- Full-text search index
CREATE INDEX IF NOT EXISTS idx_twitter_text_search
    ON raw.twitter_tweets USING GIN(to_tsvector('english', text));

-- Array index for hashtags
CREATE INDEX IF NOT EXISTS idx_twitter_hashtags
    ON raw.twitter_tweets USING GIN(hashtags);

-- ================================
-- TEAM SCHEDULE INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_schedule_game_date
    ON raw.team_schedule(game_date);

CREATE INDEX IF NOT EXISTS idx_schedule_home_team
    ON raw.team_schedule(home_team_id);

CREATE INDEX IF NOT EXISTS idx_schedule_away_team
    ON raw.team_schedule(away_team_id);

CREATE INDEX IF NOT EXISTS idx_schedule_season
    ON raw.team_schedule(season);

CREATE INDEX IF NOT EXISTS idx_schedule_status
    ON raw.team_schedule(game_status);

-- Composite index for team game lookups
CREATE INDEX IF NOT EXISTS idx_schedule_team_date
    ON raw.team_schedule(home_team_id, game_date);

-- ================================
-- GAME STATS INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_game_stats_game_id
    ON raw.game_stats(game_id);

CREATE INDEX IF NOT EXISTS idx_game_stats_team_id
    ON raw.game_stats(team_id);

-- ================================
-- PROMOTIONS INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_promotions_team
    ON raw.team_promotions(team_name);

CREATE INDEX IF NOT EXISTS idx_promotions_dates
    ON raw.team_promotions(start_date, end_date);

CREATE INDEX IF NOT EXISTS idx_promotions_type
    ON raw.team_promotions(promotion_type);

-- Array index for applicable_games
CREATE INDEX IF NOT EXISTS idx_promotions_games
    ON raw.team_promotions USING GIN(applicable_games);

-- ================================
-- ETL METADATA INDEXES
-- ================================
CREATE INDEX IF NOT EXISTS idx_etl_metadata_name
    ON raw.etl_metadata(extraction_name);

CREATE INDEX IF NOT EXISTS idx_etl_metadata_start_time
    ON raw.etl_metadata(start_time DESC);

CREATE INDEX IF NOT EXISTS idx_etl_metadata_status
    ON raw.etl_metadata(status);

-- ================================
-- ML TABLES (to be created by ML scripts)
-- ================================

-- Price Elasticity Results Table
CREATE TABLE IF NOT EXISTS ml.price_elasticity_results (
    id SERIAL PRIMARY KEY,
    team_name VARCHAR(100),
    section VARCHAR(100),
    elasticity_coefficient DECIMAL(10,4),
    r_squared DECIMAL(5,4),
    sample_size INTEGER,
    mean_price DECIMAL(10,2),
    price_range_min DECIMAL(10,2),
    price_range_max DECIMAL(10,2),
    model_version VARCHAR(50),
    trained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(team_name, section, trained_at)
);

COMMENT ON TABLE ml.price_elasticity_results IS 'Price elasticity model results by section';

-- Attendance Forecast Table
CREATE TABLE IF NOT EXISTS ml.attendance_forecast (
    id SERIAL PRIMARY KEY,
    game_id VARCHAR(100),
    game_date DATE,
    team_name VARCHAR(100),
    predicted_attendance INTEGER,
    predicted_attendance_pct DECIMAL(5,2),
    confidence_interval_lower DECIMAL(5,2),
    confidence_interval_upper DECIMAL(5,2),
    actual_attendance INTEGER,
    prediction_error DECIMAL(10,2),
    model_version VARCHAR(50),
    features_used JSONB,
    forecasted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(game_id, model_version, forecasted_at)
);

COMMENT ON TABLE ml.attendance_forecast IS 'Attendance predictions with confidence intervals';

-- Model Performance Metrics
CREATE TABLE IF NOT EXISTS ml.model_metrics (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    model_version VARCHAR(50),
    metric_name VARCHAR(100),  -- 'rmse', 'mae', 'r2', 'mape'
    metric_value DECIMAL(10,4),
    dataset VARCHAR(50),  -- 'train', 'validation', 'test'
    trained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE ml.model_metrics IS 'Model performance metrics tracking';

-- Feature Importance
CREATE TABLE IF NOT EXISTS ml.feature_importance (
    id SERIAL PRIMARY KEY,
    model_name VARCHAR(100),
    model_version VARCHAR(50),
    feature_name VARCHAR(100),
    importance_score DECIMAL(10,6),
    rank INTEGER,
    trained_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE ml.feature_importance IS 'Feature importance scores for ML models';

-- Indexes for ML tables
CREATE INDEX IF NOT EXISTS idx_elasticity_team_section
    ON ml.price_elasticity_results(team_name, section);

CREATE INDEX IF NOT EXISTS idx_forecast_game_date
    ON ml.attendance_forecast(game_date);

CREATE INDEX IF NOT EXISTS idx_forecast_team
    ON ml.attendance_forecast(team_name);

CREATE INDEX IF NOT EXISTS idx_metrics_model
    ON ml.model_metrics(model_name, model_version);

CREATE INDEX IF NOT EXISTS idx_importance_model
    ON ml.feature_importance(model_name, model_version);
