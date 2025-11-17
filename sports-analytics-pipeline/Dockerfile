FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Set working directory
WORKDIR /opt/dagster/app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    postgresql-client \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install Playwright dependencies for web scraping
RUN apt-get update && apt-get install -y \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Install Playwright browsers
RUN playwright install chromium

# Copy application code
COPY etl /opt/dagster/app/etl
COPY ml /opt/dagster/app/ml
COPY dbt_project /opt/dagster/app/dbt_project
COPY dagster_home /opt/dagster/app/dagster_home
COPY tableau /opt/dagster/app/tableau

# Create necessary directories
RUN mkdir -p /opt/dagster/dagster_home && \
    mkdir -p /opt/dagster/app/logs && \
    mkdir -p /opt/dagster/app/tableau/extracts

# Set DAGSTER_HOME
ENV DAGSTER_HOME=/opt/dagster/dagster_home

# Add app to PYTHONPATH
ENV PYTHONPATH=/opt/dagster/app:$PYTHONPATH

# Default command (override in docker-compose.yml)
CMD ["dagster-webserver", "-h", "0.0.0.0", "-p", "3000"]
