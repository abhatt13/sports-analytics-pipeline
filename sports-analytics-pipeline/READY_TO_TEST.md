# 🎉 Your Sports Analytics Pipeline is Ready to Test!

**Status:** ✅ Validation Infrastructure Complete
**Date:** 2025-01-16
**Next Step:** Test the extractors!

---

## 🚀 Quick Start (Copy & Paste These Commands)

### Step 1: Navigate to Project

```bash
cd /Users/aakashbhatt/sports-analytics-pipeline
```

### Step 2: Setup Environment (First Time Only)

```bash
# Create .env file
cp .env.template .env

# Install dependencies
pip install -r requirements.txt

# Build Docker images
docker-compose build

# Start services
docker-compose up -d

# Wait for PostgreSQL to start
sleep 30

# Initialize database
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/00_create_schemas.sql
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/01_raw_tables.sql
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/02_indexes.sql
```

###  Step 3: Validate Everything Works

```bash
# Run validation
python -m etl.main validate
```

**Expected:** You should see green checkmarks for most items, with warnings for API keys (that's OK!)

### Step 4: Test Data Extraction

```bash
# Test all extractors
python -m etl.main test-extractors
```

**Expected:** At least 4/6 extractors should work without API keys, extracting 300+ records

### Step 5: Extract Real Data!

```bash
# Weather data (3 days, ~150 records)
python -m etl.main extract-weather --lookback-days=3

# NBA schedule (~80 games)
python -m etl.main extract-schedule --seasons="2023-24"

# Game attendance (~160 records)
python -m etl.main extract-attendance --seasons="2023-24"
```

### Step 6: Verify Data in Database

```bash
# Open database
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db

# Check data
SELECT COUNT(*) as weather_records FROM raw.weather_data;
SELECT COUNT(*) as games FROM raw.team_schedule;
SELECT COUNT(*) as attendance_records FROM raw.game_attendance;

# View sample data
SELECT * FROM raw.weather_data LIMIT 5;

# Exit
\q
```

---

## ✅ What You've Built (36 Files)

### Infrastructure (14 files)
- Docker Compose configuration
- Database schemas (6 layers)
- Makefile with 60+ commands
- Environment configuration

### ETL Layer (18 files)
- 6 data extractors (tickets, attendance, weather, social, NBA, promotions)
- Database loaders with upsert support
- Rate limiters for all APIs
- Configuration management
- Connection pooling

### Validation & Testing (4 files) ✨ NEW
- **Environment validator** - Checks setup
- **Extractor tester** - Smoke tests all data sources
- **Updated CLI** - New validate & test commands
- **Updated Makefile** - Easy testing commands

### Documentation (6 files)
- README.md - Full documentation
- QUICKSTART.md - 15-minute start
- HOW_TO_TEST.md - Testing guide
- PROJECT_STATUS.md - Implementation tracker
- VALIDATION_COMPLETE.md - Validation summary
- READY_TO_TEST.md - This file

**Total: 42 files created**

---

## 🎯 Testing Checklist

Copy this and check off as you test:

```
□ Environment validation passes
  □ .env file exists
  □ Python dependencies OK
  □ Database connection works
  □ All schemas created

□ Extractor smoke tests pass
  □ Weather extractor works
  □ NBA schedule extractor works
  □ Attendance extractor works
  □ Promotions scraper works

□ Data successfully loaded
  □ Weather data in database
  □ NBA games in database
  □ Attendance records in database
  □ ETL metadata logged

□ Optional (with API keys)
  □ Reddit API configured
  □ Reddit extractor works
  □ Ticket APIs configured
  □ Ticket extractor works
```

---

## 🐛 If Something Goes Wrong

### Problem: "Database connection failed"

**Solution:**
```bash
# Check if PostgreSQL is running
docker-compose ps

# If not running:
docker-compose up -d postgres
sleep 30

# Try again
python -m etl.main test-db
```

### Problem: "Module not found"

**Solution:**
```bash
# Reinstall dependencies
pip install -r requirements.txt

# Verify installation
python -c "import pandas; import requests; import praw; print('OK')"
```

### Problem: "Schemas not found"

**Solution:**
```bash
# Initialize database
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/00_create_schemas.sql
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/01_raw_tables.sql

# Verify
python -m etl.main validate
```

### Problem: "No data extracted"

**Possible causes:**
1. API rate limiting - wait a few minutes
2. Invalid date range - try wider range
3. Network issue - check internet connection

**Debug:**
```bash
# Check logs
docker-compose logs etl-runner

# Try with minimal data
python -m etl.main extract-weather --lookback-days=1
```

---

## 📊 Expected Test Results

### Without Ticket API Keys (Reddit Works via RSS!)

```
Validation: ✅ PASS (with warnings for ticket APIs only)
Extractor Tests: 5/6 PASS
Total Records: 400-500

Working:
✓ Weather
✓ NBA Schedule
✓ Attendance
✓ Promotions
✓ Social Media (Reddit RSS feeds - no API needed!)

Not Working (Expected):
⚠ Tickets (needs SeatGeek/Ticketmaster)
```

### With All API Keys Configured

```
Validation: ✅ PASS (all green)
Extractor Tests: 6/6 PASS
Total Records: 600-700

All Working:
✓ Weather
✓ NBA Schedule
✓ Attendance
✓ Promotions
✓ Social Media (Reddit RSS + optional API)
✓ Tickets
```

---

## 🔑 Optional: Add API Keys

To unlock ticket pricing data (Reddit already works via RSS feeds!):

### Reddit Sentiment (Already Working!)

✅ **No setup needed** - Reddit works immediately via RSS feeds (no API key required)

**Test it now:**
```bash
python -m etl.main extract-social --reddit-limit=10 --twitter-limit=0
```

⚠️ **Note:** Reddit restricted free API access in 2024. The pipeline uses public RSS feeds by default.

**Optional Full API Access:**
If you need features beyond RSS feeds, request approval:
1. Request access: https://support.reddithelp.com/hc/en-us/requests/new?ticket_form_id=14868593862164
2. After approval, create app: https://old.reddit.com/prefs/apps
3. Add credentials to `.env`:
```bash
REDDIT_CLIENT_ID=your_id_here
REDDIT_CLIENT_SECRET=your_secret_here
```

### SeatGeek API (5 minutes)

1. Go to https://seatgeek.com/account/develop
2. Create app
3. Copy Client ID and Secret
4. Add to `.env`:
```bash
SEATGEEK_CLIENT_ID=your_id_here
SEATGEEK_CLIENT_SECRET=your_secret_here
```
5. Test:
```bash
python -m etl.main extract-tickets --lookback-days=30 --future-days=30
```

---

## 📈 What You Can Do Now

### Query Your Data

```sql
-- Top 5 coldest game days
SELECT game_date, location_name, AVG(temperature_f) as avg_temp
FROM raw.weather_data
GROUP BY game_date, location_name
ORDER BY avg_temp
LIMIT 5;

-- Recent Celtics games
SELECT game_date, home_team_name, away_team_name, home_score, away_score
FROM raw.team_schedule
WHERE home_team_name = 'Boston Celtics' OR away_team_name = 'Boston Celtics'
ORDER BY game_date DESC
LIMIT 10;

-- Most positive Reddit posts about Celtics
SELECT title, score, sentiment_compound, subreddit
FROM raw.reddit_posts
WHERE team_mentioned = 'celtics'
ORDER BY sentiment_compound DESC
LIMIT 5;
```

### Run Full Extraction

```bash
# Extract all data (10-30 minutes)
python -m etl.main extract-all

# Check what was extracted
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -c "SELECT extraction_name, source, records_extracted, status, start_time FROM raw.etl_metadata ORDER BY start_time DESC LIMIT 10;"
```

---

## 🎯 Next Steps

Once testing is complete:

1. ✅ **Validation complete** ← YOU ARE HERE
2. ⬜ **Build dbt models** - Transform raw data
3. ⬜ **Create ML models** - Price elasticity & forecasting
4. ⬜ **Set up Dagster** - Automate pipeline
5. ⬜ **Create Tableau dashboards** - Visualizations

---

## 📚 Documentation

- **[QUICKSTART.md](QUICKSTART.md)** - Quick start guide
- **[HOW_TO_TEST.md](HOW_TO_TEST.md)** - Detailed testing
- **[VALIDATION_COMPLETE.md](VALIDATION_COMPLETE.md)** - What was built
- **[PROJECT_STATUS.md](PROJECT_STATUS.md)** - Full status
- **[README.md](README.md)** - Complete documentation

---

## 🆘 Get Help

If you encounter issues:

1. **Check validation:** `python -m etl.main validate`
2. **View logs:** `docker-compose logs etl-runner`
3. **Test database:** `python -m etl.main test-db`
4. **Read troubleshooting:** [HOW_TO_TEST.md](HOW_TO_TEST.md)

---

## ✨ You're Ready!

Your Sports Analytics Pipeline is set up and ready to extract real NBA data!

**Start testing now:**
```bash
cd /Users/aakashbhatt/sports-analytics-pipeline
python -m etl.main validate
python -m etl.main test-extractors
```

**Good luck! 🏀📊**
