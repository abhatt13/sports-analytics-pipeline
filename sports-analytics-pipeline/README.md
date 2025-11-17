# Sports Analytics Data Pipeline

**End-to-end NBA Sports Analytics Pipeline** for Boston Celtics and San Antonio Spurs ticket demand, pricing, promotions, and fan sentiment analysis.

![Pipeline Status](https://img.shields.io/badge/status-active-success)
![Python](https://img.shields.io/badge/python-3.11-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 📊 Project Overview

This pipeline collects, processes, and analyzes:
- **Ticket Pricing** (SeatGeek, Ticketmaster APIs)
- **Game Attendance** (ESPN, Basketball-Reference)
- **Weather Data** (Open-Meteo, Meteostat)
- **Fan Sentiment** (Reddit, Twitter/X)
- **NBA Stats** (nba_api, ESPN)
- **Team Promotions** (Web scraping)

**Outputs:**
- Price elasticity models by section
- Attendance forecasts based on sentiment
- Tableau dashboards for pricing optimization
- Datadog monitoring for pipeline health

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         DATA SOURCES                            │
├────────────┬────────────┬───────────┬────────────┬──────────────┤
│ SeatGeek/  │  ESPN/     │ Open-     │ Reddit/    │ nba_api/     │
│ Ticketmaster│ BBallRef  │ Meteostat │ Twitter    │ ESPN API     │
└────────────┴────────────┴───────────┴────────────┴──────────────┘
       │            │            │           │            │
       └────────────┴────────────┴───────────┴────────────┘
                           │
                    ┌──────▼───────┐
                    │  ETL LAYER   │
                    │   (Python)   │
                    └──────┬───────┘
                           │
                  ┌────────▼─────────┐
                  │   PostgreSQL     │
                  │  (Raw Schema)    │
                  └────────┬─────────┘
                           │
                    ┌──────▼───────┐
                    │  dbt Models  │
                    │ (Transform)  │
                    └──────┬───────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
  ┌──────▼──────┐   ┌──────▼──────┐  ┌──────▼──────┐
  │   Staging   │   │    Core     │  │  Features   │
  │   Models    │   │ (Facts/Dims)│  │  Eng        │
  └──────┬──────┘   └──────┬──────┘  └──────┬──────┘
         │                 │                 │
         └─────────────────┼─────────────────┘
                           │
                    ┌──────▼───────┐
                    │  Marts Layer │
                    │  (Analytics) │
                    └──────┬───────┘
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
  ┌──────▼──────┐   ┌──────▼──────┐  ┌──────▼──────┐
  │  ML Models  │   │   Tableau   │  │   Datadog   │
  │  (sklearn)  │   │  Dashboards │  │  Monitoring │
  └─────────────┘   └─────────────┘  └─────────────┘
         │
  ┌──────▼──────┐
  │ Predictions │
  │  (ml.*)     │
  └─────────────┘

         All orchestrated by Dagster
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local development)
- API keys (see [API Setup Guide](#api-setup))

### 5-Minute Setup

```bash
# 1. Clone repository
cd sports-analytics-pipeline

# 2. Initial setup
make setup

# 3. Edit .env with your API keys
nano .env  # or use your preferred editor

# 4. Build Docker images
make build

# 5. Start all services
make up
```

**Access Points:**
- **Dagster UI**: http://localhost:3000
- **PostgreSQL**: localhost:5432
- **dbt Docs**: Run `make dbt-docs`

---

## 📦 Installation

### Option 1: Docker (Recommended)

```bash
# Setup and start
make setup
make build
make up

# Check status
make status
make health
```

### Option 2: Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Setup environment
cp .env.template .env
# Edit .env with your credentials

# Initialize database
make db-init

# Run ETL manually
python -m etl.main extract-all
```

---

## 🔑 API Setup

### Free APIs (No API Key Required!)

| Service | Cost | Signup Link | Limits | Status |
|---------|------|-------------|--------|--------|
| **Open-Meteo** | FREE | No signup required | Unlimited | ✅ Ready |
| **Meteostat** | FREE | No signup required | Unlimited | ✅ Ready |
| **nba_api** | FREE | No signup required | ~30 req/min | ✅ Ready |
| **Reddit RSS** | FREE | No signup required | Public feeds | ✅ Ready |

### Optional APIs (Recommended for Enhanced Features)

| Service | Cost | Signup Link | Limits | Purpose |
|---------|------|-------------|--------|---------|
| **SeatGeek** | FREE | [developer.seatgeek.com](https://developer.seatgeek.com) | Unlimited | Ticket pricing |
| **Ticketmaster** | FREE | [developer.ticketmaster.com](https://developer.ticketmaster.com) | 5K calls/day | Ticket pricing |
| **Reddit API** | FREE (approval required) | [Request Access](https://support.reddithelp.com/hc/en-us/requests/new?ticket_form_id=14868593862164) | 60 req/min | Enhanced social features (RSS works by default) |
| **Twitter/X** | Paid/Free accounts needed | [twscrape setup](https://github.com/vladkens/twscrape) | Varies | Social sentiment |
| **Datadog** | FREE trial | [datadoghq.com](https://datadoghq.com) | 5 hosts free | Monitoring |
| **balldontlie** | FREE tier | [balldontlie.io](https://www.balldontlie.io) | 10 req/min | NBA stats backup |

**📖 Full setup instructions**: [docs/API_SETUP.md](docs/API_SETUP.md)

---

## 💻 Usage

### Makefile Commands

```bash
# Setup & Management
make setup          # Initial project setup
make build          # Build Docker images
make up             # Start all services
make down           # Stop services
make restart        # Restart all services
make clean          # Remove all data (WARNING!)

# Data Extraction
make scrape                 # Run all extractors
make scrape-tickets         # Tickets only
make scrape-attendance      # Attendance only
make scrape-weather         # Weather only
make scrape-social          # Social media only
make scrape-schedule        # NBA schedule only
make scrape-promotions      # Promotions only

# dbt Commands
make dbt-run         # Run all dbt models
make dbt-test        # Run dbt tests
make dbt-docs        # Generate dbt documentation
make dbt-staging     # Run staging models only
make dbt-core        # Run core models only
make dbt-features    # Run feature models only
make dbt-marts       # Run marts models only

# ML Commands
make ml-train          # Train all ML models
make ml-elasticity     # Train price elasticity model
make ml-sentiment      # Train sentiment model
make ml-predict        # Generate forecasts

# Tableau
make tableau-refresh   # Generate Tableau extracts

# Full Pipeline
make pipeline-run      # Run complete pipeline: ETL → dbt → ML → Tableau

# Database
make db-init           # Initialize database
make db-reset          # Reset database (WARNING!)
make shell-db          # PostgreSQL shell

# Development
make test              # Run all tests
make logs              # View all logs
make status            # Show service status
```

### Python CLI

```bash
# ETL commands
python -m etl.main extract-all
python -m etl.main extract-tickets --lookback-days=90 --future-days=180
python -m etl.main extract-attendance --seasons="2023-24,2024-25"
python -m etl.main extract-weather --lookback-days=365
python -m etl.main extract-social --reddit-limit=200 --twitter-limit=100
python -m etl.main extract-schedule --seasons="2023-24,2024-25"
python -m etl.main extract-promotions
python -m etl.main test-db

# ML commands
python -m ml.main train-all
python -m ml.main train-elasticity
python -m ml.main train-sentiment
python -m ml.main predict
```

---

## 📊 Data Pipeline

### 1. Raw Layer
Raw data from APIs and web scraping:
- `raw.ticket_prices` - SeatGeek, Ticketmaster
- `raw.game_attendance` - ESPN, Basketball-Reference
- `raw.weather_data` - Open-Meteo, Meteostat
- `raw.reddit_posts` - Reddit RSS feeds (fallback to PRAW API if configured)
- `raw.twitter_tweets` - Twitter/X
- `raw.team_schedule` - nba_api, ESPN
- `raw.team_promotions` - Web scraping

### 2. Staging Layer (dbt)
Cleaned and deduplicated data:
- `staging.stg_tickets`
- `staging.stg_attendance`
- `staging.stg_weather`
- `staging.stg_sentiment`

### 3. Core Layer (dbt)
Business entities:
- `core.fact_ticket_sales`
- `core.fact_game_attendance`
- `core.dim_games`
- `core.dim_sections`
- `core.dim_teams`

### 4. Features Layer (dbt)
Feature engineering:
- `features.feat_price_metrics`
- `features.feat_sentiment_aggregates`
- `features.feat_weather_impact`
- `features.feat_team_performance`

### 5. Marts Layer (dbt)
Analytics-ready tables:
- `marts.price_elasticity_section`
- `marts.sentiment_vs_attendance`

### 6. ML Layer
Model outputs:
- `ml.price_elasticity_results`
- `ml.attendance_forecast`
- `ml.model_metrics`
- `ml.feature_importance`

---

## 🤖 Machine Learning Models

### 1. Price Elasticity Model
**Type:** Linear Regression
**Features:**
- `log(price)`, `section`, `day_of_week`, `opponent_rank`, `weather`

**Target:**
- `log(tickets_sold)` or `attendance_pct`

**Output:**
- Elasticity coefficients per section
- Optimal pricing recommendations

**File:** [ml/models/price_elasticity_model.py](ml/models/price_elasticity_model.py)

### 2. Sentiment-Based Attendance Forecast
**Type:** Random Forest Regressor
**Features:**
- `sentiment_score_lag_1d`, `sentiment_score_lag_3d`
- `day_of_week`, `home_away`, `opponent_win_pct`
- `recent_team_performance`, `promo_active`

**Target:**
- `attendance_pct`

**Output:**
- 7-day attendance forecasts
- Confidence intervals
- Feature importance

**File:** [ml/models/sentiment_attendance_model.py](ml/models/sentiment_attendance_model.py)

### 3. Sentiment Analysis
**Model:** VADER (pre-trained)
**Input:** Reddit posts, tweets
**Output:** Sentiment scores (-1 to +1)

---

## 📈 Tableau Dashboards

### 1. Pricing Command Center
**File:** `tableau/workbooks/pricing_command_center.twb`

**Sheets:**
1. **Elasticity Heatmap** - Price sensitivity by section
2. **Promo Uplift Analysis** - Revenue impact of promotions
3. **Optimal Pricing Recommendations** - Suggested prices by section

**Filters:** Team, Season, Date Range, Section

### 2. Sentiment vs Attendance
**File:** `tableau/workbooks/sentiment_attendance.twb`

**Sheets:**
1. **Sentiment Time Series** - Daily sentiment with attendance overlay
2. **Lag Correlation Matrix** - Sentiment lead/lag analysis
3. **7-Day Attendance Forecast** - Predictions with confidence intervals

**Filters:** Team, Date Range

---

## 📊 Datadog Monitoring

### Metrics Tracked

```python
# Ingestion counts
pipeline.etl.records_ingested (by source, team)

# Model performance
pipeline.ml.model_rmse
pipeline.ml.model_r2

# Pipeline health
pipeline.duration.seconds
pipeline.freshness.hours_since_last_run

# dbt metrics
pipeline.dbt.model_runtime
pipeline.dbt.test_failures
```

### Setup
1. Sign up at [datadoghq.com](https://www.datadoghq.com)
2. Get API key from [app.datadoghq.com/organization-settings/api-keys](https://app.datadoghq.com/organization-settings/api-keys)
3. Add to `.env`: `DATADOG_API_KEY=your_key_here`
4. Set `DATADOG_ENABLED=true`
5. Restart services: `make restart`

---

## 🗂️ Project Structure

```
sports-analytics-pipeline/
├── etl/                           # ETL layer
│   ├── extractors/                # Data extractors
│   │   ├── ticket_extractor.py    # SeatGeek, Ticketmaster
│   │   ├── attendance_extractor.py # ESPN, Basketball-Reference
│   │   ├── weather_extractor.py   # Open-Meteo, Meteostat
│   │   ├── social_extractor.py    # Reddit, Twitter
│   │   ├── nba_extractor.py       # nba_api, ESPN API
│   │   └── promotions_scraper.py  # Web scraping
│   ├── loaders/                   # Database loaders
│   │   └── postgres_loader.py
│   ├── utils/                     # Utilities
│   │   ├── config.py              # Configuration
│   │   ├── db_connection.py       # DB connection pool
│   │   ├── logger.py              # Logging
│   │   └── rate_limiter.py        # API rate limiting
│   └── main.py                    # CLI interface
│
├── dbt_project/                   # dbt transformations
│   ├── models/
│   │   ├── staging/               # Staging models
│   │   ├── core/                  # Facts & dimensions
│   │   ├── features/              # Feature engineering
│   │   └── marts/                 # Analytics tables
│   ├── dbt_project.yml
│   └── profiles.yml
│
├── ml/                            # Machine learning
│   ├── models/
│   │   ├── price_elasticity_model.py
│   │   ├── sentiment_attendance_model.py
│   │   └── sentiment_analyzer.py
│   ├── utils/
│   │   ├── feature_engineering.py
│   │   └── model_evaluation.py
│   └── main.py
│
├── dagster_home/                  # Orchestration
│   ├── pipelines/
│   │   ├── etl_pipeline.py
│   │   ├── dbt_pipeline.py
│   │   ├── ml_pipeline.py
│   │   └── tableau_refresh.py
│   ├── sensors/
│   │   └── freshness_sensor.py
│   ├── schedules/
│   │   └── daily_schedule.py
│   └── monitoring/
│       └── datadog_metrics.py
│
├── tableau/                       # Tableau assets
│   ├── workbooks/
│   │   ├── pricing_command_center.twb
│   │   └── sentiment_attendance.twb
│   └── scripts/
│       └── generate_hyper_extract.py
│
├── sql/                           # Database schemas
│   ├── 00_create_schemas.sql
│   ├── 01_raw_tables.sql
│   └── 02_indexes.sql
│
├── docs/                          # Documentation
│   ├── API_SETUP.md
│   ├── DATA_DICTIONARY.md
│   └── METRICS_GUIDE.md
│
├── tests/                         # Tests
│   ├── unit/
│   └── integration/
│
├── docker-compose.yml             # Docker services
├── Dockerfile
├── Makefile                       # Command shortcuts
├── requirements.txt               # Python dependencies
├── .env.template                  # Environment template
└── README.md                      # This file
```

---

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific test suites
make test-unit
make test-integration

# Run dbt tests
make dbt-test
```

---

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Test connection
make test-db
python -m etl.main test-db

# Check PostgreSQL logs
make logs-db

# Reset database
make db-reset
```

### ETL Extraction Failures
```bash
# Check logs
make logs-etl

# Test individual extractors
python -m etl.main extract-tickets
python -m etl.main extract-weather

# Verify API credentials in .env
cat .env | grep API_KEY
```

### Docker Issues
```bash
# Rebuild images
make clean
make build

# View all logs
make logs

# Check service health
make health
```

---

## 📚 Documentation

- **[API Setup Guide](docs/API_SETUP.md)** - Step-by-step API credential setup
- **[Data Dictionary](docs/DATA_DICTIONARY.md)** - Schema and field descriptions
- **[Metrics Guide](docs/METRICS_GUIDE.md)** - Understanding model outputs

---

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Submit a pull request

---

## 📄 License

MIT License - see LICENSE file for details

---

## 🙏 Acknowledgments

**Data Sources:**
- SeatGeek, Ticketmaster (ticket pricing)
- ESPN, Basketball-Reference (attendance, stats)
- Open-Meteo, Meteostat (weather)
- Reddit, Twitter/X (social sentiment)
- nba_api (NBA stats)

**Libraries:**
- nba_api, basketball-reference-scraper
- feedparser (Reddit RSS), praw (Reddit API - optional), vaderSentiment
- pandas, scikit-learn
- dbt, Dagster
- pantab (Tableau integration)

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/sports-analytics-pipeline/issues)
- **Documentation**: [/docs](/docs)
- **Email**: your.email@example.com

---

**Built with ❤️ for NBA Analytics**
