# How to Test Your Sports Analytics Pipeline

This guide will help you verify that all components are working correctly.

---

## 🎯 Testing Strategy

We'll test in 3 phases:
1. **Environment Validation** - Check setup
2. **Extractor Smoke Tests** - Verify data fetching
3. **End-to-End Test** - Full pipeline run

---

## Phase 1: Environment Validation

### Test 1: Check Prerequisites

```bash
cd /Users/aakashbhatt/sports-analytics-pipeline

# Run validation
python -m etl.main validate
```

**What it checks:**
- ✅ .env file exists
- ✅ Python dependencies installed
- ✅ Database connection
- ✅ Database schemas created
- ⚠️ API credentials (warns if missing, doesn't fail)

**Expected Result:**
```
✓ .env file: FOUND
✓ Python Dependencies: OK
✓ Database Connection: OK
✓ Database Schemas: OK (6/6)
✓ Weather APIs: OK (Open-Meteo & Meteostat - FREE)
✓ NBA APIs: OK (nba_api & ESPN - FREE)
⚠ Reddit API: NOT CONFIGURED
⚠ SeatGeek API: NOT CONFIGURED
✅ ENVIRONMENT READY!
```

### Test 2: Quick Database Test

```bash
# Test database connection
python -m etl.main test-db
```

**Expected Result:**
```
✓ Database connection successful!
```

---

## Phase 2: Extractor Smoke Tests

### Test 3: Run All Extractor Tests

```bash
# Test all extractors with minimal data
python -m etl.main test-extractors
```

**What it does:**
- Extracts 3 days of weather data
- Fetches NBA schedule for 2023-24
- Gets attendance data for 2023-24
- Scrapes current promotions
- Tries Reddit (5 posts)
- Tries ticket pricing (if APIs configured)

**Expected Result (without API keys):**
```
[NO API KEY NEEDED] Testing: Weather (Open-Meteo/Meteostat)
✓ SUCCESS: Extracted 144 records in 3.21s

[NO API KEY NEEDED] Testing: NBA Schedule (nba_api/ESPN)
✓ SUCCESS: Extracted 82 records in 5.43s

[NO API KEY NEEDED] Testing: Attendance (Basketball-Reference)
✓ SUCCESS: Extracted 164 records in 12.67s

[NO API KEY NEEDED] Testing: Promotions (Web Scraping)
✓ SUCCESS: Extracted 4 records in 2.11s

[API KEY REQUIRED] Testing: Social Media (Reddit/Twitter)
⚠ WARNING: No data extracted (check if API is configured)

[API KEY REQUIRED] Testing: Ticket Pricing (SeatGeek/Ticketmaster)
⚠ WARNING: No data extracted (check if API is configured)

TEST SUMMARY
✓ Successful: 4/6
⚠ Warnings: 2/6
✗ Failed: 0/6
Total records extracted: 394
```

### Test 4: Individual Extractor Tests

Test each extractor separately to isolate issues:

#### Weather (No API key needed)

```bash
python -m etl.main extract-weather --lookback-days=3
```

**Expected:** 100+ records for Boston & San Antonio

#### NBA Schedule (No API key needed)

```bash
python -m etl.main extract-schedule --seasons="2023-24"
```

**Expected:** 80+ games for Celtics & Spurs

#### Attendance (No API key needed)

```bash
python -m etl.main extract-attendance --seasons="2023-24"
```

**Expected:** 160+ game attendance records

#### Promotions (No API key needed)

```bash
python -m etl.main extract-promotions
```

**Expected:** 0-10 promotions (depends on current offers)

#### Reddit (Requires API setup)

```bash
python -m etl.main extract-social --reddit-limit=10 --twitter-limit=0
```

**Expected:** 10+ Reddit posts with sentiment scores

#### Tickets (Requires API setup)

```bash
python -m etl.main extract-tickets --lookback-days=30 --future-days=30
```

**Expected:** 50+ ticket price records

---

## Phase 3: Data Verification

### Test 5: Verify Data in Database

```bash
# Open database shell
docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db
```

**Run these queries:**

```sql
-- Check all tables
\dt raw.*

-- Count records in each table
SELECT 'weather' as table_name, COUNT(*) FROM raw.weather_data
UNION ALL
SELECT 'schedule', COUNT(*) FROM raw.team_schedule
UNION ALL
SELECT 'attendance', COUNT(*) FROM raw.game_attendance
UNION ALL
SELECT 'reddit', COUNT(*) FROM raw.reddit_posts
UNION ALL
SELECT 'tickets', COUNT(*) FROM raw.ticket_prices
UNION ALL
SELECT 'promotions', COUNT(*) FROM raw.team_promotions;

-- Check weather data
SELECT location_name, weather_date, temperature_f, conditions
FROM raw.weather_data
ORDER BY weather_date DESC
LIMIT 5;

-- Check NBA games
SELECT game_date, home_team_name, away_team_name, game_status
FROM raw.team_schedule
ORDER BY game_date DESC
LIMIT 5;

-- Check sentiment scores
SELECT subreddit, title, team_mentioned, sentiment_compound
FROM raw.reddit_posts
ORDER BY created_utc DESC
LIMIT 5;

-- Check ETL metadata
SELECT extraction_name, source, records_extracted, status, start_time
FROM raw.etl_metadata
ORDER BY start_time DESC
LIMIT 10;

-- Exit
\q
```

**Expected Results:**
- All tables should exist
- Each table should have records (except those requiring API keys)
- ETL metadata should show successful extractions

---

## Phase 4: Error Handling Tests

### Test 6: Test with Invalid API Keys

1. Edit `.env` and set invalid Reddit credentials:
```bash
REDDIT_CLIENT_ID=invalid_id
REDDIT_CLIENT_SECRET=invalid_secret
```

2. Run extraction:
```bash
python -m etl.main extract-social --reddit-limit=5
```

**Expected:** Graceful failure with helpful error message

### Test 7: Test with Missing Dependencies

1. Temporarily uninstall a package:
```bash
pip uninstall vaderSentiment -y
```

2. Run validation:
```bash
python -m etl.main validate
```

**Expected:** Validation fails with clear error about missing package

3. Reinstall:
```bash
pip install vaderSentiment
```

### Test 8: Test Database Connection Failure

1. Stop PostgreSQL:
```bash
docker-compose stop postgres
```

2. Run extraction:
```bash
python -m etl.main extract-weather --lookback-days=1
```

**Expected:** Clear error about database connection

3. Restart PostgreSQL:
```bash
docker-compose start postgres
sleep 10
```

---

## Phase 5: Performance Tests

### Test 9: Large Data Extraction

```bash
# Extract 1 year of weather data
time python -m etl.main extract-weather --lookback-days=365
```

**Expected:**
- Completes in < 2 minutes
- ~17,000+ records (2 locations × 365 days × 24 hours)
- No rate limiting errors

### Test 10: Full Pipeline Run

```bash
# Extract all data (this may take 10-30 minutes)
time python -m etl.main extract-all
```

**Expected:**
- All extractors run sequentially
- Summary shows records extracted from each source
- ETL metadata logged for all extractions

---

## ✅ Success Criteria

Your pipeline is ready if:

- [x] Environment validation passes
- [x] At least 4/6 extractors work (weather, NBA, attendance, promotions)
- [x] Data is successfully loaded to database
- [x] ETL metadata is logged
- [x] No fatal errors in logs

**Optional (with API keys):**
- [ ] Reddit extraction works
- [ ] Ticket pricing extraction works
- [ ] Twitter extraction works (if configured)

---

## 🐛 Common Issues & Fixes

### Issue 1: "Module not found"
**Solution:** `pip install -r requirements.txt`

### Issue 2: "Database connection failed"
**Solution:**
```bash
docker-compose up -d postgres
sleep 10
python -m etl.main test-db
```

### Issue 3: "Basketball-Reference rate limiting"
**Solution:** Wait 3 minutes between extractions (library handles this)

### Issue 4: "Reddit API 401 Unauthorized"
**Solution:** Verify credentials at https://www.reddit.com/prefs/apps

### Issue 5: "No schemas found"
**Solution:**
```bash
make db-init
python -m etl.main validate
```

---

## 📊 Test Results Template

Copy this to document your test results:

```
# My Test Results

Date: ___________
Version: 1.0.0

## Phase 1: Environment Validation
- [ ] .env file exists
- [ ] Python dependencies OK
- [ ] Database connection OK
- [ ] Schemas created (6/6)

## Phase 2: Extractor Tests
- [ ] Weather: ___ records in ___s
- [ ] NBA Schedule: ___ records in ___s
- [ ] Attendance: ___ records in ___s
- [ ] Promotions: ___ records in ___s
- [ ] Reddit: ___ records in ___s (or N/A if no API)
- [ ] Tickets: ___ records in ___s (or N/A if no API)

## Phase 3: Data Verification
- [ ] All raw tables exist
- [ ] Data loaded successfully
- [ ] ETL metadata logged

## Issues Found:
1. _______________
2. _______________

## Status: PASS / FAIL / PARTIAL
```

---

## 🎯 Next Steps After Testing

Once all tests pass:

1. **Set up API keys** for Reddit and ticket pricing (optional but recommended)
2. **Build dbt models** to transform raw data
3. **Train ML models** for predictions
4. **Set up Dagster** for automation
5. **Create Tableau dashboards** for visualization

See [README.md](README.md) for next steps!

---

**Happy testing! 🧪**
