# Sports Analytics Pipeline - Quick Start Guide

Get your pipeline running in **15 minutes** (without API keys) or **30 minutes** (with all APIs configured).

---

## 🚀 Fast Track (No API Keys Required)

Test the pipeline immediately with **FREE** data sources that don't need API credentials:

### Step 1: Initial Setup (2 minutes)

```bash
cd /Users/aakashbhatt/sports-analytics-pipeline

# Create environment file
cp .env.template .env

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Start Services (3 minutes)

```bash
# Build Docker images
docker-compose build

# Start all services
docker-compose up -d

# Wait 30 seconds for PostgreSQL to initialize
sleep 30

# Initialize database
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/00_create_schemas.sql
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/01_raw_tables.sql
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/02_indexes.sql
```

### Step 3: Validate Environment (1 minute)

```bash
# Check everything is working
python -m etl.main validate
```

**Expected output:**
```
✓ .env file: FOUND
✓ Python Dependencies: OK
✓ Database Connection: OK
✓ Database Schemas: OK (6/6)
✓ Weather APIs: OK (Open-Meteo & Meteostat - FREE)
✓ NBA APIs: OK (nba_api & ESPN - FREE)
✓ Reddit: RSS FEEDS AVAILABLE (no API key required)
  ℹ Reddit API is optional - RSS feeds work automatically
⚠ SeatGeek API: NOT CONFIGURED
⚠ Ticketmaster API: NOT CONFIGURED
✅ ENVIRONMENT READY!
```

### Step 4: Extract Data! (5 minutes)

```bash
# Test with 3-day weather data (100% FREE, no API key!)
python -m etl.main extract-weather --lookback-days=3

# Test with NBA schedule (100% FREE!)
python -m etl.main extract-schedule --seasons="2023-24"

# Test with attendance data (100% FREE!)
python -m etl.main extract-attendance --seasons="2023-24"
```

### Step 5: Verify Data (2 minutes)

```bash
# Open PostgreSQL shell
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db

# Check data
\dt raw.*                                          # List tables
SELECT COUNT(*) FROM raw.weather_data;             # Weather records
SELECT COUNT(*) FROM raw.team_schedule;            # NBA games
SELECT * FROM raw.weather_data LIMIT 5;            # Sample data
\q                                                 # Quit
```

**🎉 Congratulations! Your pipeline extracted real NBA data!**

---

## 🔑 Full Setup (With All APIs - 30 minutes)

To unlock all features (Reddit sentiment, ticket pricing, etc.), configure these FREE APIs:

### 1. Reddit Sentiment (Already Working!) - **NO SETUP NEEDED**

**Why:** Get fan sentiment from r/bostonceltics and r/NBASpurs

**Status:** ✅ **Works immediately via RSS feeds (no API key required)**

⚠️ **IMPORTANT:** Reddit restricted free API access in 2024. The pipeline automatically uses public RSS feeds as the default method - no authentication needed!

**Test it now:**
```bash
python -m etl.main extract-social --reddit-limit=10 --twitter-limit=0
```

**Optional - Full Reddit API Access:**
If you need more features beyond RSS feeds, you can request API approval:
1. Request access: https://support.reddithelp.com/hc/en-us/requests/new?ticket_form_id=14868593862164
2. After approval, create app at: https://old.reddit.com/prefs/apps
3. Choose "script" type, redirect URI: http://localhost:8080
4. Add credentials to .env:
   ```bash
   REDDIT_CLIENT_ID=your_client_id_here
   REDDIT_CLIENT_SECRET=your_client_secret_here
   ```

**Note:** Most users don't need API approval - RSS feeds provide the same sentiment data!

### 2. SeatGeek API (5 minutes) - **RECOMMENDED**

**Why:** Get real-time ticket prices

**Setup:**
1. Go to https://seatgeek.com/account/develop
2. Sign up / Log in
3. Create a new app
4. Copy **Client ID** and **Client Secret**

**Add to .env:**
```bash
SEATGEEK_CLIENT_ID=your_client_id_here
SEATGEEK_CLIENT_SECRET=your_client_secret_here
```

**Test:**
```bash
python -m etl.main extract-tickets --lookback-days=30 --future-days=60
```

### 3. Ticketmaster API (5 minutes) - **RECOMMENDED**

**Why:** Additional ticket pricing data

**Setup:**
1. Go to https://developer.ticketmaster.com
2. Sign up / Log in
3. Go to **Apps** → **Create a New App**
4. Copy **Consumer Key** (this is your API key)

**Add to .env:**
```bash
TICKETMASTER_API_KEY=your_api_key_here
```

**Test:**
```bash
python -m etl.main extract-tickets --lookback-days=30 --future-days=60
```

### 4. Datadog (Optional - 10 minutes)

**Why:** Monitor pipeline health and performance

**Setup:**
1. Go to https://www.datadoghq.com
2. Sign up for FREE trial
3. Go to **Organization Settings** → **API Keys**
4. Create new API key
5. Copy API key

**Add to .env:**
```bash
DATADOG_API_KEY=your_api_key_here
DATADOG_ENABLED=true
```

---

## ✅ Validation Commands

### Check Environment

```bash
# Full validation (checks all APIs, database, dependencies)
python -m etl.main validate

# Or use make command
make validate
```

### Test All Extractors

```bash
# Run smoke tests on all extractors
python -m etl.main test-extractors

# Or use make command
make test-extractors
```

### Quick Test (Free APIs Only)

```bash
# Test weather + NBA (no API keys needed)
make quick-test
```

---

## 📊 What Can You Do Now?

### Extract Data from Specific Sources

```bash
# Weather (3 days)
python -m etl.main extract-weather --lookback-days=3

# NBA Schedule (2023-24 season)
python -m etl.main extract-schedule --seasons="2023-24"

# Attendance (2023-24 season)
python -m etl.main extract-attendance --seasons="2023-24"

# Social Media (requires Reddit API)
python -m etl.main extract-social --reddit-limit=50

# Ticket Prices (requires SeatGeek/Ticketmaster APIs)
python -m etl.main extract-tickets --lookback-days=90 --future-days=180

# Team Promotions (web scraping)
python -m etl.main extract-promotions

# ALL DATA
python -m etl.main extract-all
```

### Query Your Data

```bash
# Open database shell
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db

# Example queries:
SELECT location_name, AVG(temperature_f) as avg_temp
FROM raw.weather_data
GROUP BY location_name;

SELECT game_date, home_team_name, away_team_name, home_score, away_score
FROM raw.team_schedule
WHERE game_status = 'Final'
ORDER BY game_date DESC
LIMIT 10;

SELECT subreddit, title, score, sentiment_compound
FROM raw.reddit_posts
WHERE team_mentioned = 'celtics'
ORDER BY score DESC
LIMIT 5;
```

### Check Extraction History

```bash
# View ETL metadata
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db

SELECT extraction_name, source, records_extracted, start_time, status
FROM raw.etl_metadata
ORDER BY start_time DESC
LIMIT 10;
```

---

## 🐛 Troubleshooting

### Issue: "Database connection failed"

**Solution:**
```bash
# Check if PostgreSQL is running
docker-compose ps

# Restart services
docker-compose restart

# Check logs
docker-compose logs postgres
```

### Issue: "Missing packages"

**Solution:**
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Or rebuild Docker image
docker-compose build
```

### Issue: "API authentication failed"

**Solution:**
```bash
# Verify credentials in .env
cat .env | grep CLIENT_ID
cat .env | grep API_KEY

# Make sure you copied the correct values
# Reddit: client_id and client_secret
# SeatGeek: client_id and client_secret
# Ticketmaster: api_key (Consumer Key)
```

### Issue: "No data extracted"

**Possible causes:**
1. **API rate limiting** - Wait a few minutes and try again
2. **Invalid API credentials** - Double-check .env file
3. **No events in date range** - Try wider date range
4. **Website structure changed** - Check extraction logs

**Debug:**
```bash
# Check logs
docker-compose logs etl-runner

# Run validation
python -m etl.main validate

# Test specific extractor
python -m etl.main extract-weather --lookback-days=1
```

### Issue: "Schemas not found"

**Solution:**
```bash
# Initialize database
make db-init

# Or manually:
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/00_create_schemas.sql
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/01_raw_tables.sql
```

---

## 📖 Next Steps

Once you've successfully extracted data:

1. **Build dbt models** - Transform raw data into analytics-ready tables
2. **Train ML models** - Price elasticity and attendance forecasting
3. **Create Tableau dashboards** - Visualize insights
4. **Set up Dagster** - Automate the entire pipeline

See [README.md](README.md) for full documentation.

---

## 🆘 Need Help?

- **Check validation:** `python -m etl.main validate`
- **Test extractors:** `python -m etl.main test-extractors`
- **View logs:** `docker-compose logs`
- **Check PROJECT_STATUS.md** for current implementation status

---

**Happy analyzing! 🏀📊**
