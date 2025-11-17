# Connecting to dbt Cloud

This guide walks you through connecting your Sports Analytics dbt project to dbt Cloud.

## Prerequisites

- ✅ dbt Cloud account (sign up at [cloud.getdbt.com](https://cloud.getdbt.com))
- ✅ GitHub/GitLab account
- ✅ PostgreSQL database accessible from internet (or use SSH tunnel)

---

## Step 1: Push Project to GitHub

### Initialize Git (if not done)

```bash
cd /Users/aakashbhatt/sports-analytics-pipeline
git init
git add dbt_project/
git add etl/
git add infrastructure/
git add .env.template
git add *.md
git commit -m "Initial commit: Sports Analytics Pipeline with dbt"
```

### Create GitHub Repository

1. Go to [github.com](https://github.com) and create a new repository
2. Name it: `sports-analytics-pipeline`
3. Make it **Private** (recommended - contains your data pipeline)
4. Don't initialize with README (you already have one)

### Push to GitHub

```bash
git remote add origin https://github.com/YOUR_USERNAME/sports-analytics-pipeline.git
git branch -M main
git push -u origin main
```

---

## Step 2: Set Up Database Access

### Option A: Use SSH Tunnel (Recommended for Local DB)

If your PostgreSQL is running locally, you'll need SSH access:

1. **Set up SSH tunnel on your machine:**
   ```bash
   # On your Mac, enable Remote Login:
   # System Settings → General → Sharing → Remote Login (turn ON)

   # Get your public IP:
   curl ifconfig.me
   ```

2. **dbt Cloud will SSH into your machine and tunnel to localhost:5433**

### Option B: Expose PostgreSQL Publicly (Not Recommended)

⚠️ Only for testing - not secure for production!

```bash
# Update docker-compose.yml to bind to 0.0.0.0
# Then configure firewall to allow port 5433 from dbt Cloud IPs
```

### Option C: Use Cloud Database (Best for Production)

Migrate your PostgreSQL to:
- AWS RDS
- Google Cloud SQL
- Azure Database for PostgreSQL
- Heroku Postgres
- Supabase

Then use the public connection string in dbt Cloud.

---

## Step 3: Connect to dbt Cloud

### 3.1: Create New Project

1. Go to [cloud.getdbt.com](https://cloud.getdbt.com)
2. Click **"Create a new project"**
3. Name: `Sports Analytics Pipeline`

### 3.2: Connect Git Repository

1. Click **"Connect GitHub"**
2. Authorize dbt Cloud to access your repositories
3. Select your `sports-analytics-pipeline` repository
4. **Set subdirectory**: `dbt_project/`
   - ✅ This tells dbt Cloud where your dbt project lives

### 3.3: Configure Database Connection

**Connection Details:**

```yaml
Database Type: PostgreSQL
Connection Name: sports_analytics_dev

# For SSH Tunnel (if using local DB):
Host: localhost
Port: 5433
Database: sports_analytics_db
Username: sports_analytics
Password: [your password from .env]

SSH Tunnel:
  Host: YOUR_PUBLIC_IP
  Port: 22
  Username: YOUR_MAC_USERNAME

# For Cloud Database:
Host: your-db-host.region.provider.com
Port: 5432
Database: sports_analytics_db
Username: sports_analytics
Password: [your password]
```

**Advanced Settings:**

```yaml
Schema: staging
Threads: 4
Keepalives Idle: 0
Connect Timeout: 10
Search Path: staging,core,features,marts,raw,public
```

### 3.4: Test Connection

Click **"Test Connection"**

✅ Should see: "Connection successful!"

---

## Step 4: Set Up Development Environment

### 4.1: Create Development Credentials

1. Go to **"Your Profile"** → **"Credentials"**
2. Click **"Add Credentials"**
3. For **Development**, use same connection as above
4. Schema: `dbt_YOUR_NAME` (e.g., `dbt_aakash`)
   - This creates your personal dev schema

### 4.2: Initialize dbt Project

1. Go to **"Develop"** tab
2. Click **"Initialize your project"**
3. dbt Cloud will:
   - Clone your repo
   - Install dependencies (`dbt deps`)
   - Verify connection

---

## Step 5: Run Your First Job

### 5.1: Create Deployment Environment

1. Go to **"Environments"**
2. Click **"Create Environment"**
3. Name: `Production`
4. **Connection:** Use same database but schema: `prod`
5. **dbt Version:** 1.10.x (latest)

### 5.2: Create Job

1. Go to **"Jobs"**
2. Click **"Create Job"**
3. **Name:** Daily dbt Run
4. **Environment:** Production
5. **Commands:**
   ```bash
   dbt deps
   dbt run
   dbt test
   ```
6. **Schedule:** Daily at 2:00 AM UTC
7. **Notifications:**
   - ✅ On failure: Email
   - ✅ On success: Email (optional)

### 5.3: Run Job Manually

1. Click **"Run now"**
2. Watch the live logs
3. See model execution in real-time

---

## Step 6: Explore Your Models in dbt Cloud

### 6.1: View Lineage Graph

1. Go to **"Explore"** → **"Lineage"**
2. See visual flow: raw → staging → core → features → marts
3. Click any model to see:
   - SQL code
   - Column descriptions
   - Test results
   - Dependencies

### 6.2: Use Cloud IDE

1. Go to **"Develop"** tab
2. Edit models directly in browser
3. Preview results with `dbt compile`
4. Run individual models: `dbt run --select stg_reddit_sentiment`

### 6.3: Generate Documentation

1. Jobs automatically generate docs on each run
2. View at: **"Documentation"** tab
3. Share link with your team

---

## Step 7: Set Up CI/CD (Optional)

### 7.1: Create CI Job

1. Go to **"Jobs"** → **"Create Job"**
2. **Name:** PR Checks
3. **Environment:** Production
4. **Trigger:** On Pull Request
5. **Commands:**
   ```bash
   dbt deps
   dbt run --select state:modified+
   dbt test --select state:modified+
   ```

This runs only changed models when you open a PR!

---

## Environment Variables in dbt Cloud

Since dbt Cloud doesn't have access to your local `.env` file, you'll need to:

### Option 1: Use dbt Cloud Environment Variables

1. Go to **"Environments"** → **"Development"** → **"Settings"**
2. Under **"Environment Variables"**, add:
   ```
   POSTGRES_PASSWORD: your_password
   POSTGRES_USER: sports_analytics
   POSTGRES_DB: sports_analytics_db
   POSTGRES_PORT: 5433
   ```

### Option 2: Hardcode in Connection (Less Secure)

Just enter values directly in the connection settings.

---

## What You Get with dbt Cloud

### Free Tier (Developer License)
- ✅ 1 developer seat
- ✅ Unlimited models
- ✅ Unlimited runs
- ✅ IDE access
- ✅ Documentation hosting
- ✅ Job scheduling
- ✅ Git integration

### Team Tier ($100/month)
- Everything in Free, plus:
- 👥 8 developer seats
- 🔐 SSO
- 📊 Advanced metrics
- 🎯 Semantic layer

### Enterprise Tier (Custom)
- Everything in Team, plus:
- 🏢 Unlimited seats
- 🔒 Advanced security
- 📞 Dedicated support

---

## Troubleshooting

### Connection Fails

**Problem:** "Could not connect to database"

**Solutions:**
1. Check firewall allows dbt Cloud IPs
2. Verify SSH tunnel is working
3. Test connection locally first:
   ```bash
   psql -h 127.0.0.1 -p 5433 -U sports_analytics -d sports_analytics_db
   ```

### Models Fail to Run

**Problem:** "Relation does not exist"

**Solutions:**
1. Make sure raw data is loaded
2. Run ETL first: `python3 -m etl.main extract-all`
3. Check schema permissions

### Git Sync Issues

**Problem:** "Could not find dbt_project.yml"

**Solutions:**
1. Verify subdirectory is set to `dbt_project/`
2. Check `dbt_project.yml` is in repo
3. Make sure `.gitignore` doesn't exclude it

---

## Alternative: Keep Using Local dbt

If you prefer local development, you can still:

```bash
# Run models locally
cd dbt_project
./run_dbt.sh run

# View docs locally
./run_dbt.sh docs serve

# Schedule with cron
crontab -e
# Add: 0 2 * * * cd /path/to/dbt_project && ./run_dbt.sh run
```

---

## Next Steps

Once connected to dbt Cloud:

1. ✅ Set up scheduled runs
2. ✅ Configure Slack notifications
3. ✅ Share documentation link with team
4. ✅ Create CI checks for pull requests
5. ✅ Monitor run history and performance

---

**Ready to transform your data in the cloud!** ☁️
