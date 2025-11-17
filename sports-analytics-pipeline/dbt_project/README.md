# Sports Analytics dbt Project

This dbt project transforms raw NBA data into analytics-ready datasets for machine learning and business intelligence.

## Project Structure

```
dbt_project/
├── models/
│   ├── staging/        # 8 models - Clean and standardize raw data
│   ├── core/          # 7 models - Business entities (facts and dimensions)
│   ├── features/      # 5 models - ML feature engineering
│   └── marts/         # 3 models - Analytics-ready datasets
├── macros/            # 4 macros - Reusable SQL functions
├── dbt_project.yml    # Project configuration
├── profiles.yml       # Database connections
└── packages.yml       # dbt package dependencies

Total: 27 SQL models + 4 macros
```

## Data Layers

### Staging Models (`staging/`)
Clean and standardize raw data from the ETL pipeline:

1. **stg_tickets.sql** - Ticket pricing with deduplication and price tiers
2. **stg_weather.sql** - Weather data with temperature categorization
3. **stg_reddit_sentiment.sql** - Reddit posts with sentiment scores
4. **stg_schedule.sql** - NBA schedule with team filtering
5. **stg_attendance.sql** - Game attendance with capacity metrics
6. **stg_promotions.sql** - Promotional campaigns with categorization
7. **stg_game_stats.sql** - Game statistics with efficiency metrics
8. **stg_twitter_sentiment.sql** - Twitter posts with virality indicators

### Core Models (`core/`)
Business entities following dimensional modeling:

**Fact Tables:**
- **fact_ticket_sales.sql** - Ticket transactions with pricing and context
- **fact_game_attendance.sql** - Attendance with sentiment and weather

**Dimension Tables:**
- **dim_games.sql** - Game information and outcomes
- **dim_sections.sql** - Venue section characteristics
- **dim_teams.sql** - Team statistics by season
- **dim_promotions.sql** - Promotion effectiveness metrics
- **dim_calendar.sql** - Date dimension with NBA season info

### Feature Models (`features/`)
ML-ready feature engineering:

1. **feat_price_metrics.sql** - Price elasticity features (35+ columns)
2. **feat_sentiment_aggregates.sql** - Sentiment trends and rolling averages
3. **feat_weather_impact.sql** - Weather severity and comfort indices
4. **feat_team_performance.sql** - Win streaks, momentum, form indicators
5. **feat_promotion_impact.sql** - Promotion lift calculations

### Mart Models (`marts/`)
Analytics datasets optimized for specific use cases:

1. **mart_price_elasticity_section.sql** - Price elasticity ML dataset
2. **mart_sentiment_vs_attendance.sql** - Sentiment forecasting ML dataset
3. **mart_performance_dashboard.sql** - Executive KPI dashboard

## Getting Started

### 1. Install dbt Dependencies

```bash
cd dbt_project
dbt deps
```

This installs:
- dbt-utils (utility functions)
- audit_helper (model comparisons)
- codegen (SQL generation)

### 2. Test Database Connection

```bash
dbt debug
```

### 3. Run Models

```bash
# Run all models
dbt run

# Run specific layer
dbt run --select staging
dbt run --select core
dbt run --select features
dbt run --select marts

# Run specific model and its dependencies
dbt run --select +mart_price_elasticity_section
```

### 4. Test Data Quality

```bash
# Run all tests
dbt test

# Test specific models
dbt test --select staging
dbt test --select fact_ticket_sales
```

### 5. Generate Documentation

```bash
# Generate docs
dbt docs generate

# Serve documentation site
dbt docs serve
```

Opens at http://localhost:8080 with interactive lineage graphs.

## Model Dependencies

```
raw tables (PostgreSQL)
    ↓
staging models (views)
    ↓
core models (tables) ← used by features
    ↓
feature models (tables)
    ↓
mart models (tables) → ML models & Tableau
```

## Key Features

### Data Quality Tests
- Unique/not null constraints on primary keys
- Accepted values for categorical columns
- Custom tests for positive values
- Expression tests for ranges (e.g., capacity_pct 0-100)

### Macros
- `get_nba_teams()` - Returns Celtics and Spurs team IDs
- `cents_to_dollars()` - Convert cents to dollars
- `generate_schema_name()` - Custom schema naming
- `positive_values` - Custom test for positive values

### Materializations
- **Staging**: Views (ephemeral, always fresh)
- **Core**: Tables (persistent for joins)
- **Features**: Tables (expensive calculations cached)
- **Marts**: Tables (optimized for analytics)

## Database Schemas

Models are organized into PostgreSQL schemas:

- `raw.*` - Raw data from ETL (source tables)
- `staging.*` - Staging models
- `core.*` - Core models
- `features.*` - Feature models
- `marts.*` - Mart models

## Environment Profiles

Two profiles configured in `profiles.yml`:

### Development
- Database: `sports_analytics_db`
- Schema: `dbt_dev_{schema}`
- Threads: 4

### Production
- Database: `sports_analytics_db`
- Schema: `{schema}` (raw, staging, core, features, marts)
- Threads: 8

Switch with:
```bash
dbt run --target prod
```

## ML Model Integration

### Price Elasticity Model
Uses: `mart_price_elasticity_section`

Features:
- Price metrics (premium ratio, elasticity, variability)
- Team performance (win %, scoring averages)
- Weather (temperature, precipitation, severity)
- Game characteristics (weekend, prime time, opponent)

Target: `ticket_price` or `quantity_sold`

### Sentiment Forecasting Model
Uses: `mart_sentiment_vs_attendance`

Features:
- Sentiment scores (1d, 3d, 7d rolling averages)
- Engagement metrics (posts, likes, viral content)
- Team performance (win streaks, momentum)
- Weather and promotions

Target: `actual_attendance` or `actual_capacity_pct`

## Maintenance

### Refresh All Models
```bash
# Full refresh (rebuild all tables)
dbt run --full-refresh

# Incremental refresh (default)
dbt run
```

### Update Specific Models
```bash
# Rebuild just one model
dbt run --select mart_performance_dashboard --full-refresh
```

### Debug Issues
```bash
# Compile SQL without running
dbt compile --select model_name

# Show compiled SQL
cat target/compiled/sports_analytics/models/path/to/model.sql
```

## Performance Tips

1. **Parallel Execution**: dbt runs models in parallel based on dependencies
2. **Incremental Models**: For large tables, consider incremental materialization
3. **Indexes**: Add indexes in post-hooks for frequently joined columns
4. **Partitioning**: Consider date partitioning for time-series data

## Common Tasks

### Add a New Model
1. Create SQL file in appropriate directory
2. Add to `schema.yml` with tests
3. Run: `dbt run --select your_new_model`

### Update Source Schema
1. Edit SQL schema in `/infrastructure/sql/schemas/`
2. Run ETL to populate new columns
3. Update `models/staging/schema.yml` sources
4. Update staging models to include new columns

### Troubleshooting

**Issue**: Model fails with "relation does not exist"
- **Solution**: Run dependencies first: `dbt run --select +model_name`

**Issue**: Tests failing on empty tables
- **Solution**: Run ETL extractors first to populate raw data

**Issue**: Performance degradation
- **Solution**: Use `--full-refresh` to rebuild tables, check for missing indexes

## Next Steps

1. **Run dbt Models**: After ETL extracts data
2. **Train ML Models**: Use mart datasets
3. **Create Tableau Dashboards**: Connect to mart tables
4. **Set Up Dagster**: Automate dbt runs after ETL
5. **Monitor Data Quality**: Schedule dbt tests

## Resources

- [dbt Documentation](https://docs.getdbt.com/)
- [dbt Best Practices](https://docs.getdbt.com/guides/best-practices)
- [dbt Discourse](https://discourse.getdbt.com/)
- Project docs: Run `dbt docs serve`
