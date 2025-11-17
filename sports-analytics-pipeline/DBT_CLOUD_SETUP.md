# dbt Cloud Setup Guide - Easy Options

Since your PostgreSQL is running locally, here are your options to connect it to dbt Cloud:

---

## ⭐ RECOMMENDED: Use Supabase (Free PostgreSQL in Cloud)

**Easiest option - Move your data to a free cloud database**

### Step 1: Create Supabase Account

1. Go to [supabase.com](https://supabase.com)
2. Click "Start your project"
3. Sign in with GitHub
4. Create new project:
   - Name: `sports-analytics`
   - Database Password: (save this!)
   - Region: Choose closest to you
   - Free tier: ✅ No credit card required

### Step 2: Get Connection Details

After project is created:
1. Go to Settings → Database
2. Copy connection details:
   ```
   Host: db.xxxxx.supabase.co
   Port: 5432
   Database: postgres
   User: postgres
   Password: [your password]
   ```

### Step 3: Migrate Data

```bash
# Dump your local database
cd /Users/aakashbhatt/sports-analytics-pipeline
docker-compose exec postgres pg_dump -U sports_analytics sports_analytics_db > backup.sql

# Restore to Supabase
psql "postgresql://postgres:[PASSWORD]@db.xxxxx.supabase.co:5432/postgres" < backup.sql
```

### Step 4: Update Your .env

```bash
# Update these in your .env file:
POSTGRES_HOST=db.xxxxx.supabase.co
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_supabase_password
POSTGRES_DB=postgres
```

### Step 5: Connect dbt Cloud

1. Go to [cloud.getdbt.com](https://cloud.getdbt.com)
2. Create new project
3. Database connection:
   - Type: PostgreSQL
   - Host: `db.xxxxx.supabase.co`
   - Port: `5432`
   - Database: `postgres`
   - Username: `postgres`
   - Password: [your password]
   - Schema: `staging`

✅ **Done!** dbt Cloud can now access your database.

---

## Option 2: Use Neon (Alternative Free PostgreSQL)

[Neon](https://neon.tech) - Similar to Supabase, also free tier

1. Sign up at [neon.tech](https://neon.tech)
2. Create project (no credit card)
3. Get connection string
4. Migrate data same as Supabase
5. Connect to dbt Cloud

---

## Option 3: Use Railway (Free PostgreSQL with GitHub)

[Railway](https://railway.app) - Free $5/month credit

1. Sign up at [railway.app](https://railway.app)
2. New Project → PostgreSQL
3. Copy connection details
4. Migrate data
5. Connect to dbt Cloud

---

## Option 4: Expose Local PostgreSQL (Advanced)

### A. Using Cloudflare Tunnel (Free, No CC)

```bash
# Install cloudflared
brew install cloudflare/cloudflare/cloudflared

# Authenticate
cloudflared tunnel login

# Create tunnel
cloudflared tunnel create sports-analytics

# Configure tunnel
cat > ~/.cloudflared/config.yml <<EOF
tunnel: [YOUR-TUNNEL-ID]
credentials-file: /Users/aakashbhatt/.cloudflared/[YOUR-TUNNEL-ID].json

ingress:
  - hostname: sports-db.your-domain.com
    service: tcp://localhost:5433
  - service: http_status:404
EOF

# Run tunnel
cloudflared tunnel run sports-analytics
```

**Note:** Requires custom domain

### B. Using ngrok (Requires Credit Card)

```bash
# Add card at: https://dashboard.ngrok.com/settings#id-verification
# Then:
ngrok tcp 5433
# Copy the tcp://X.tcp.ngrok.io:XXXXX URL
```

### C. Using localhost.run (Free, Simple)

```bash
ssh -R 5433:localhost:5433 nokey@localhost.run
# Get the connection URL
```

---

## 🎯 What I Recommend

**For You:** Use **Supabase** (Option 1)

Why?
- ✅ Completely free forever
- ✅ No credit card needed
- ✅ Fast setup (5 minutes)
- ✅ Better than local DB:
  - Automatic backups
  - Point-in-time recovery
  - Connection pooling
  - Built-in monitoring
  - Access from anywhere
- ✅ Perfect for dbt Cloud
- ✅ Easy to migrate back if needed

---

## Step-by-Step: Supabase Migration (Detailed)

### 1. Create Supabase Project

```bash
# Go to supabase.com → New Project
# Save these details:
SUPABASE_HOST=db.xxxxxxxxxxxxx.supabase.co
SUPABASE_PASSWORD=your_secure_password
```

### 2. Backup Local Data

```bash
cd /Users/aakashbhatt/sports-analytics-pipeline

# Backup raw data
docker-compose exec postgres pg_dump \
  -U sports_analytics \
  -d sports_analytics_db \
  --schema=raw \
  --data-only \
  > data_backup.sql

# Backup schema
docker-compose exec postgres pg_dump \
  -U sports_analytics \
  -d sports_analytics_db \
  --schema-only \
  > schema_backup.sql
```

### 3. Restore to Supabase

```bash
# Install psql if needed
brew install postgresql

# Restore schema
psql "postgresql://postgres:${SUPABASE_PASSWORD}@${SUPABASE_HOST}:5432/postgres" \
  < infrastructure/sql/schemas/create_schemas.sql

# Restore data
psql "postgresql://postgres:${SUPABASE_PASSWORD}@${SUPABASE_HOST}:5432/postgres" \
  < data_backup.sql
```

### 4. Update Configuration

```bash
# Update .env
cat >> .env <<EOF

# Supabase Database
POSTGRES_HOST=${SUPABASE_HOST}
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=${SUPABASE_PASSWORD}
POSTGRES_DB=postgres
EOF
```

### 5. Test Connection

```bash
# Test Python connection
python3 -m etl.main validate

# Test dbt connection
cd dbt_project
./run_dbt.sh debug
```

### 6. Run ETL to Supabase

```bash
# Extract fresh data to Supabase
python3 -m etl.main extract-weather --lookback-days=7
python3 -m etl.main extract-social --reddit-limit=50
python3 -m etl.main extract-schedule --seasons="2024-25"

# Run dbt models
cd dbt_project
./run_dbt.sh run
```

### 7. Connect dbt Cloud

Now your database is accessible from anywhere!

1. Go to [cloud.getdbt.com](https://cloud.getdbt.com)
2. New Project → PostgreSQL
3. Enter Supabase connection details
4. Test connection ✅
5. Set up jobs and scheduling

---

## Cost Comparison

| Option | Free Tier | Requires CC? | Setup Time |
|--------|-----------|--------------|------------|
| **Supabase** | 500MB, unlimited API | ❌ No | 5 min |
| **Neon** | 512MB, 3 projects | ❌ No | 5 min |
| **Railway** | $5/month credit | ✅ Yes | 5 min |
| **ngrok** | TCP tunnels | ✅ Yes | 2 min |
| **Cloudflare** | Unlimited | ❌ No | 15 min (need domain) |

---

## Want Me to Help?

I can help you:

1. **✅ Set up Supabase** (recommended)
   - I'll guide you through migration
   - Update all configs
   - Test connections

2. **📊 Keep using local dbt docs** (what you have now)
   - No cloud setup needed
   - Everything works locally
   - Access at http://localhost:8080

Which would you prefer?
