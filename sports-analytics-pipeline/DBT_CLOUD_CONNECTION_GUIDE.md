# dbt Cloud Connection Guide

**Date:** 2025-11-17
**Status:** ✅ ngrok Tunnel Active

---

## 🎉 Your Database is Now Accessible!

Your local PostgreSQL database is now accessible from the internet via ngrok tunnel.

### ngrok Tunnel Details

```
Public URL: tcp://4.tcp.ngrok.io:12589
Local Address: localhost:5433
Status: Running
```

⚠️ **Important**: Keep the ngrok tunnel running while using dbt Cloud. If you restart your computer or close the terminal, you'll need to restart the tunnel.

---

## Step 1: Connect to dbt Cloud

### A. Go to dbt Cloud

1. Open your browser and go to: https://cloud.getdbt.com
2. Sign in to your dbt Cloud account
3. Click **"Create Project"** or select your existing project

### B. Configure Database Connection

When prompted for database connection details, enter:

```
Connection Type: PostgreSQL

Host: 4.tcp.ngrok.io
Port: 12589
Database: sports_analytics_db
Username: sports_analytics
Password: [Your PostgreSQL password from .env file]

Schema: staging
```

**To find your password:**
```bash
cd /Users/aakashbhatt/sports-analytics-pipeline
cat .env | grep POSTGRES_PASSWORD
```

### C. Advanced Settings (Optional)

```
Threads: 4
Connection Timeout: 10
Keepalives Idle: 0
```

---

## Step 2: Connect Your GitHub Repository

### A. Link GitHub Account

1. In dbt Cloud, go to **Account Settings** → **Integrations**
2. Click **"Link GitHub Account"**
3. Authorize dbt Cloud to access your GitHub

### B. Connect Repository

1. Go to your dbt Cloud project
2. Click **"Setup Repository"**
3. Select your repository: `sports-analytics-pipeline`
4. Set project subdirectory: `dbt_project`

---

## Step 3: Test Connection

### A. Test Database Connection

1. In dbt Cloud project settings, click **"Test Connection"**
2. You should see: ✅ **Connection successful**

### B. Run Your First Job

1. Go to **"Jobs"** in dbt Cloud
2. Click **"Create Job"**
3. Configure job:
   - Name: `Daily Transform`
   - Commands:
     ```
     dbt deps
     dbt run
     dbt test
     ```
4. Click **"Run Now"**

---

## Step 4: View Your Models

### A. In dbt Cloud IDE

1. Click **"Develop"** in the top menu
2. Browse your models in the left sidebar
3. Edit and run models directly in the IDE

### B. In Documentation

1. Click **"Documentation"** in the top menu
2. View your data lineage DAG
3. Explore model descriptions and tests

---

## Managing the ngrok Tunnel

### Check Tunnel Status

```bash
curl -s http://localhost:4041/api/tunnels | python3 -m json.tool
```

### Restart Tunnel (if needed)

```bash
# Kill existing tunnel
pkill -f "ngrok tcp"

# Start new tunnel
ngrok tcp 5433
```

You'll get a new URL, so you'll need to update dbt Cloud connection settings.

### Keep Tunnel Running Permanently

**Option 1: Use tmux/screen**
```bash
tmux new -s ngrok
ngrok tcp 5433
# Press Ctrl+B, then D to detach
```

**Option 2: Create systemd service (Mac alternative: launchd)**
```bash
# Create ~/Library/LaunchAgents/com.ngrok.sports-analytics.plist
# (Advanced - ask if needed)
```

---

## Troubleshooting

### Connection Failed in dbt Cloud

1. **Check tunnel is running:**
   ```bash
   curl http://localhost:4041/api/tunnels
   ```

2. **Check PostgreSQL is running:**
   ```bash
   cd /Users/aakashbhatt/sports-analytics-pipeline
   docker-compose ps
   ```

3. **Test connection locally:**
   ```bash
   psql "postgresql://sports_analytics:PASSWORD@4.tcp.ngrok.io:12589/sports_analytics_db"
   ```

### ngrok Tunnel Keeps Disconnecting

- ngrok free tier disconnects after 8 hours
- Restart the tunnel with the command above
- Consider ngrok paid plan for persistent URLs ($8/month)

### Password Authentication Failed

- Verify password from `.env` file
- Password should NOT contain quotes in dbt Cloud
- Try resetting password in PostgreSQL:
  ```bash
  docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -c "ALTER USER sports_analytics WITH PASSWORD 'new_password';"
  ```

---

## dbt Cloud Features You Can Now Use

### 1. Visual IDE
- Edit models in browser
- Run SQL queries
- Preview results

### 2. Job Scheduling
- Schedule daily/hourly transformations
- Email notifications on failure
- Automatic retry on error

### 3. Documentation Hosting
- Share docs with team
- Auto-generate on each run
- Searchable data catalog

### 4. CI/CD Integration
- Run tests on pull requests
- Prevent bad code from merging
- Automated dbt runs on merge

### 5. Monitoring & Alerts
- Job run history
- Model performance metrics
- Data quality alerts

---

## Current Project Status

### Data Available in Database

| Schema | Table/View | Rows | Status |
|--------|-----------|------|--------|
| raw | weather_data | 96 | ✅ |
| raw | reddit_posts | 30 | ✅ |
| raw | team_schedule | 259 | ✅ |
| staging | stg_weather | 96 | ✅ |
| staging | stg_reddit_sentiment | 30 | ✅ |

### dbt Models Ready to Run

- **Staging**: 8 models (2 tested successfully)
- **Core**: 7 models (ready to run)
- **Features**: 5 models (ready to run)
- **Marts**: 3 models (ready to run)

---

## Next Steps After Connection

### 1. Run All Models in dbt Cloud

```bash
dbt deps
dbt run --select staging
dbt run --select core
dbt run --select features
dbt run --select marts
```

### 2. Set Up Scheduled Jobs

Create jobs for:
- Daily data refresh (ETL + dbt)
- Hourly sentiment updates
- Weekly data quality tests

### 3. Extract More Data

```bash
# Run locally, data will sync to dbt Cloud
python3 -m etl.main extract-tickets --lookback-days=30
python3 -m etl.main extract-attendance --lookback-days=365
python3 -m etl.main extract-social --reddit-limit=100
```

---

## Security Notes

⚠️ **Important Security Considerations:**

1. **ngrok exposes your database to the internet**
   - Only use for development/testing
   - Don't store sensitive personal data
   - Keep ngrok tunnel URL private

2. **Use strong password**
   - Change default password in `.env`
   - Use at least 16 characters
   - Mix letters, numbers, symbols

3. **For production:**
   - Use cloud database (Supabase/AWS RDS)
   - Enable SSL connections
   - Use IP allowlisting

---

## Alternative: Migrate to Cloud Database

If you want a more permanent solution without keeping ngrok running:

1. **Supabase** (Recommended)
   - Free tier: 500MB
   - No credit card needed
   - Automatic backups
   - Better security
   - See: [DBT_CLOUD_SETUP.md](DBT_CLOUD_SETUP.md)

2. **AWS RDS**
   - Free tier: 12 months
   - Production-ready
   - Automated backups

3. **Neon**
   - Free tier: 512MB
   - Serverless PostgreSQL
   - Auto-scaling

---

## Quick Reference

### Connection Details
```
Host: 4.tcp.ngrok.io
Port: 12589
Database: sports_analytics_db
Username: sports_analytics
Password: [from .env]
```

### Useful Commands
```bash
# Check tunnel status
curl -s http://localhost:4041/api/tunnels | python3 -c "import sys, json; print(json.load(sys.stdin)['tunnels'][0]['public_url'])"

# Restart PostgreSQL
cd /Users/aakashbhatt/sports-analytics-pipeline
docker-compose restart postgres

# View dbt docs locally
cd dbt_project
./run_dbt.sh docs serve --port 8080

# Run dbt locally
./run_dbt.sh run
```

---

## Support

- **dbt Cloud Docs**: https://docs.getdbt.com/docs/cloud/about-cloud/dbt-cloud-features
- **ngrok Docs**: https://ngrok.com/docs
- **PostgreSQL Connection Issues**: Check [DBT_TESTING_RESULTS.md](DBT_TESTING_RESULTS.md)

---

**You're all set!** 🚀

Your Sports Analytics Pipeline is now accessible from dbt Cloud. You can develop, test, and deploy your data transformations from anywhere.
