-- ================================
-- Sports Analytics Pipeline
-- Raw Layer Table Definitions
-- ================================

-- ================================
-- TICKET PRICING DATA
-- ================================
CREATE TABLE IF NOT EXISTS raw.ticket_prices (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,  -- 'seatgeek', 'ticketmaster'
    event_id VARCHAR(100),
    event_name VARCHAR(255),
    event_date TIMESTAMP,
    team_name VARCHAR(100),
    venue_name VARCHAR(255),
    section VARCHAR(100),
    row_info VARCHAR(50),
    price_min DECIMAL(10,2),
    price_max DECIMAL(10,2),
    price_average DECIMAL(10,2),
    tickets_available INTEGER,
    listing_count INTEGER,
    currency VARCHAR(10) DEFAULT 'USD',
    raw_json JSONB,  -- Store full API response
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, event_id, section, extracted_at)
);

COMMENT ON TABLE raw.ticket_prices IS 'Ticket pricing data from SeatGeek and Ticketmaster APIs';

-- ================================
-- GAME ATTENDANCE DATA
-- ================================
CREATE TABLE IF NOT EXISTS raw.game_attendance (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,  -- 'espn', 'basketball_reference'
    game_id VARCHAR(100),
    game_date DATE,
    season VARCHAR(20),
    team_name VARCHAR(100),
    home_away VARCHAR(10),  -- 'HOME', 'AWAY'
    opponent VARCHAR(100),
    attendance INTEGER,
    capacity INTEGER,
    attendance_pct DECIMAL(5,2),
    venue_name VARCHAR(255),
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, game_id)
);

COMMENT ON TABLE raw.game_attendance IS 'Game attendance data from ESPN and Basketball-Reference';

-- ================================
-- WEATHER DATA
-- ================================
CREATE TABLE IF NOT EXISTS raw.weather_data (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,  -- 'open_meteo', 'meteostat', 'noaa'
    location_name VARCHAR(100),
    latitude DECIMAL(10,6),
    longitude DECIMAL(10,6),
    weather_date DATE,
    weather_time TIME,
    temperature_f DECIMAL(5,2),
    temperature_c DECIMAL(5,2),
    feels_like_f DECIMAL(5,2),
    humidity INTEGER,
    precipitation_inches DECIMAL(5,2),
    precipitation_mm DECIMAL(5,2),
    wind_speed_mph DECIMAL(5,2),
    wind_direction VARCHAR(10),
    conditions VARCHAR(100),
    visibility_miles DECIMAL(5,2),
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(source, location_name, weather_date, weather_time)
);

COMMENT ON TABLE raw.weather_data IS 'Weather data for game days from Open-Meteo, Meteostat, and NOAA';

-- ================================
-- SOCIAL MEDIA - REDDIT
-- ================================
CREATE TABLE IF NOT EXISTS raw.reddit_posts (
    id SERIAL PRIMARY KEY,
    post_id VARCHAR(50) UNIQUE NOT NULL,
    subreddit VARCHAR(100),
    title TEXT,
    body TEXT,
    author VARCHAR(100),
    created_utc TIMESTAMP,
    score INTEGER,
    upvote_ratio DECIMAL(3,2),
    num_comments INTEGER,
    url TEXT,
    is_self BOOLEAN,
    link_flair_text VARCHAR(255),
    team_mentioned VARCHAR(100),  -- 'celtics', 'spurs', 'both', 'none'
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE raw.reddit_posts IS 'Reddit posts from r/bostonceltics, r/NBASpurs, and r/nba';

CREATE TABLE IF NOT EXISTS raw.reddit_comments (
    id SERIAL PRIMARY KEY,
    comment_id VARCHAR(50) UNIQUE NOT NULL,
    post_id VARCHAR(50) REFERENCES raw.reddit_posts(post_id),
    parent_id VARCHAR(50),
    author VARCHAR(100),
    body TEXT,
    created_utc TIMESTAMP,
    score INTEGER,
    is_submitter BOOLEAN,
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE raw.reddit_comments IS 'Reddit comments from tracked posts';

-- ================================
-- SOCIAL MEDIA - TWITTER
-- ================================
CREATE TABLE IF NOT EXISTS raw.twitter_tweets (
    id SERIAL PRIMARY KEY,
    tweet_id VARCHAR(50) UNIQUE NOT NULL,
    author_id VARCHAR(50),
    author_username VARCHAR(100),
    text TEXT,
    created_at TIMESTAMP,
    like_count INTEGER,
    retweet_count INTEGER,
    reply_count INTEGER,
    quote_count INTEGER,
    hashtags TEXT[],
    mentions TEXT[],
    team_mentioned VARCHAR(100),  -- 'celtics', 'spurs', 'both', 'none'
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE raw.twitter_tweets IS 'Tweets about Celtics and Spurs from Twitter/X';

-- ================================
-- NBA SCHEDULE AND STATS
-- ================================
CREATE TABLE IF NOT EXISTS raw.team_schedule (
    id SERIAL PRIMARY KEY,
    game_id VARCHAR(100) UNIQUE NOT NULL,
    game_date DATE,
    game_time TIME,
    season VARCHAR(20),
    season_type VARCHAR(50),  -- 'Regular Season', 'Playoffs'
    home_team_id VARCHAR(50),
    home_team_name VARCHAR(100),
    away_team_id VARCHAR(50),
    away_team_name VARCHAR(100),
    venue_id VARCHAR(50),
    venue_name VARCHAR(255),
    home_score INTEGER,
    away_score INTEGER,
    game_status VARCHAR(50),  -- 'Scheduled', 'Final', 'In Progress'
    broadcast_networks TEXT[],
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE raw.team_schedule IS 'NBA game schedule from nba_api and ESPN';

CREATE TABLE IF NOT EXISTS raw.game_stats (
    id SERIAL PRIMARY KEY,
    game_id VARCHAR(100) NOT NULL,
    team_id VARCHAR(50),
    team_name VARCHAR(100),
    points INTEGER,
    field_goals_made INTEGER,
    field_goals_attempted INTEGER,
    three_pointers_made INTEGER,
    three_pointers_attempted INTEGER,
    free_throws_made INTEGER,
    free_throws_attempted INTEGER,
    rebounds_offensive INTEGER,
    rebounds_defensive INTEGER,
    rebounds_total INTEGER,
    assists INTEGER,
    steals INTEGER,
    blocks INTEGER,
    turnovers INTEGER,
    fouls INTEGER,
    raw_json JSONB,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(game_id, team_id)
);

COMMENT ON TABLE raw.game_stats IS 'Game-level team statistics';

-- ================================
-- TEAM PROMOTIONS
-- ================================
CREATE TABLE IF NOT EXISTS raw.team_promotions (
    id SERIAL PRIMARY KEY,
    source_url TEXT,
    team_name VARCHAR(100),
    promotion_name VARCHAR(255),
    promotion_type VARCHAR(100),  -- 'discount', 'giveaway', 'theme_night', 'special_event'
    description TEXT,
    start_date DATE,
    end_date DATE,
    applicable_games TEXT[],  -- Array of game IDs
    discount_amount VARCHAR(50),
    discount_type VARCHAR(50),  -- 'percentage', 'fixed_amount', 'bogo', 'none'
    terms_and_conditions TEXT,
    raw_html TEXT,
    extracted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

COMMENT ON TABLE raw.team_promotions IS 'Promotional campaigns scraped from team websites';

-- ================================
-- ETL METADATA (Track extraction runs)
-- ================================
CREATE TABLE IF NOT EXISTS raw.etl_metadata (
    id SERIAL PRIMARY KEY,
    extraction_name VARCHAR(100) NOT NULL,
    source VARCHAR(100),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    status VARCHAR(50),  -- 'success', 'failure', 'partial'
    records_extracted INTEGER,
    error_message TEXT,
    execution_context JSONB
);

COMMENT ON TABLE raw.etl_metadata IS 'Metadata tracking for ETL extraction runs';
