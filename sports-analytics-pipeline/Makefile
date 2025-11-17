.PHONY: help setup build up down restart logs clean scrape dbt-run dbt-test ml-train tableau-refresh test shell-etl shell-db

# Default target
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Sports Analytics Pipeline - Makefile Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

setup: ## Initial setup - copy .env.template to .env and install dependencies
	@echo "$(BLUE)Setting up Sports Analytics Pipeline...$(NC)"
	@if [ ! -f .env ]; then \
		cp .env.template .env; \
		echo "$(GREEN)✓ Created .env file from template$(NC)"; \
		echo "$(YELLOW)⚠  Please edit .env and add your API keys!$(NC)"; \
	else \
		echo "$(YELLOW)⚠  .env file already exists, skipping...$(NC)"; \
	fi
	@echo "$(BLUE)Installing Python dependencies locally...$(NC)"
	@pip install -r requirements.txt
	@echo "$(GREEN)✓ Setup complete!$(NC)"
	@echo "$(YELLOW)Next steps:$(NC)"
	@echo "  1. Edit .env file with your API keys"
	@echo "  2. Run 'make validate' to check environment"
	@echo "  3. Run 'make build' to build Docker images"
	@echo "  4. Run 'make up' to start services"
	@echo "  5. Run 'make test-extractors' to verify data extraction"

build: ## Build Docker images
	@echo "$(BLUE)Building Docker images...$(NC)"
	docker-compose build
	@echo "$(GREEN)✓ Docker images built successfully!$(NC)"

up: ## Start all services
	@echo "$(BLUE)Starting all services...$(NC)"
	docker-compose up -d
	@echo "$(GREEN)✓ Services started!$(NC)"
	@echo "$(YELLOW)Access Dagster UI at: http://localhost:3000$(NC)"
	@echo "$(YELLOW)PostgreSQL available at: localhost:5432$(NC)"

down: ## Stop all services
	@echo "$(BLUE)Stopping all services...$(NC)"
	docker-compose down
	@echo "$(GREEN)✓ Services stopped!$(NC)"

restart: down up ## Restart all services

logs: ## View logs from all services
	docker-compose logs -f

logs-dagster: ## View Dagster webserver logs
	docker-compose logs -f dagster-webserver

logs-daemon: ## View Dagster daemon logs
	docker-compose logs -f dagster-daemon

logs-etl: ## View ETL runner logs
	docker-compose logs -f etl-runner

logs-db: ## View PostgreSQL logs
	docker-compose logs -f postgres

clean: ## Stop services and remove volumes (WARNING: deletes all data!)
	@echo "$(RED)WARNING: This will delete all database data!$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to cancel, or Enter to continue...$(NC)"
	@read dummy
	docker-compose down -v
	@echo "$(GREEN)✓ Services stopped and volumes removed!$(NC)"

# ETL Commands
scrape: ## Run all data extractors
	@echo "$(BLUE)Running data extraction...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-all
	@echo "$(GREEN)✓ Data extraction complete!$(NC)"

scrape-tickets: ## Extract ticket pricing data
	@echo "$(BLUE)Extracting ticket data...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-tickets
	@echo "$(GREEN)✓ Ticket data extracted!$(NC)"

scrape-attendance: ## Extract attendance data
	@echo "$(BLUE)Extracting attendance data...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-attendance
	@echo "$(GREEN)✓ Attendance data extracted!$(NC)"

scrape-weather: ## Extract weather data
	@echo "$(BLUE)Extracting weather data...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-weather
	@echo "$(GREEN)✓ Weather data extracted!$(NC)"

scrape-social: ## Extract social media sentiment
	@echo "$(BLUE)Extracting social media data...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-social
	@echo "$(GREEN)✓ Social media data extracted!$(NC)"

scrape-schedule: ## Extract NBA schedule and stats
	@echo "$(BLUE)Extracting NBA schedule...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-schedule
	@echo "$(GREEN)✓ Schedule data extracted!$(NC)"

scrape-promotions: ## Scrape team promotions
	@echo "$(BLUE)Scraping promotional data...$(NC)"
	docker-compose exec etl-runner python -m etl.main extract-promotions
	@echo "$(GREEN)✓ Promotions data scraped!$(NC)"

# dbt Commands
dbt-run: ## Run all dbt models
	@echo "$(BLUE)Running dbt models...$(NC)"
	docker-compose exec etl-runner dbt run --project-dir /opt/dagster/app/dbt_project
	@echo "$(GREEN)✓ dbt models executed!$(NC)"

dbt-test: ## Run dbt tests
	@echo "$(BLUE)Running dbt tests...$(NC)"
	docker-compose exec etl-runner dbt test --project-dir /opt/dagster/app/dbt_project
	@echo "$(GREEN)✓ dbt tests complete!$(NC)"

dbt-docs: ## Generate and serve dbt documentation
	@echo "$(BLUE)Generating dbt documentation...$(NC)"
	docker-compose exec etl-runner dbt docs generate --project-dir /opt/dagster/app/dbt_project
	docker-compose exec etl-runner dbt docs serve --project-dir /opt/dagster/app/dbt_project --port 8080
	@echo "$(GREEN)✓ dbt docs available at http://localhost:8080$(NC)"

dbt-staging: ## Run only staging models
	docker-compose exec etl-runner dbt run --project-dir /opt/dagster/app/dbt_project --select staging.*

dbt-core: ## Run only core models
	docker-compose exec etl-runner dbt run --project-dir /opt/dagster/app/dbt_project --select core.*

dbt-features: ## Run only feature models
	docker-compose exec etl-runner dbt run --project-dir /opt/dagster/app/dbt_project --select features.*

dbt-marts: ## Run only marts models
	docker-compose exec etl-runner dbt run --project-dir /opt/dagster/app/dbt_project --select marts.*

# ML Commands
ml-train: ## Train all ML models
	@echo "$(BLUE)Training ML models...$(NC)"
	docker-compose exec etl-runner python -m ml.main train-all
	@echo "$(GREEN)✓ ML models trained!$(NC)"

ml-elasticity: ## Train price elasticity model
	@echo "$(BLUE)Training price elasticity model...$(NC)"
	docker-compose exec etl-runner python -m ml.main train-elasticity
	@echo "$(GREEN)✓ Price elasticity model trained!$(NC)"

ml-sentiment: ## Train sentiment-based attendance model
	@echo "$(BLUE)Training sentiment model...$(NC)"
	docker-compose exec etl-runner python -m ml.main train-sentiment
	@echo "$(GREEN)✓ Sentiment model trained!$(NC)"

ml-predict: ## Generate attendance forecasts
	@echo "$(BLUE)Generating predictions...$(NC)"
	docker-compose exec etl-runner python -m ml.main predict
	@echo "$(GREEN)✓ Predictions generated!$(NC)"

# Tableau Commands
tableau-refresh: ## Generate Tableau Hyper extracts
	@echo "$(BLUE)Generating Tableau extracts...$(NC)"
	docker-compose exec etl-runner python -m tableau.scripts.generate_hyper_extract
	@echo "$(GREEN)✓ Tableau extracts generated at tableau/extracts/$(NC)"

# Full Pipeline
pipeline-run: scrape dbt-run ml-train tableau-refresh ## Run full pipeline: ETL -> dbt -> ML -> Tableau
	@echo "$(GREEN)✓ Full pipeline executed successfully!$(NC)"

# Validation & Testing
validate: ## Validate environment setup and configuration
	@echo "$(BLUE)Validating environment...$(NC)"
	python -m etl.main validate

test-extractors: ## Run smoke tests on all data extractors
	@echo "$(BLUE)Testing all extractors...$(NC)"
	python -m etl.main test-extractors

quick-test: ## Quick test with free APIs only (weather, NBA, attendance)
	@echo "$(BLUE)Running quick test (no API keys required)...$(NC)"
	@python -m etl.main extract-weather --lookback-days=3
	@python -m etl.main extract-schedule --seasons="2023-24"
	@echo "$(GREEN)✓ Quick test complete!$(NC)"

# Database Commands
shell-db: ## Open PostgreSQL shell
	docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db

db-init: ## Initialize database schemas
	@echo "$(BLUE)Initializing database schemas...$(NC)"
	docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/00_create_schemas.sql
	docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/01_raw_tables.sql
	docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -f /docker-entrypoint-initdb.d/02_indexes.sql
	@echo "$(GREEN)✓ Database initialized!$(NC)"

db-reset: ## Reset database (WARNING: deletes all data!)
	@echo "$(RED)WARNING: This will delete all data in the database!$(NC)"
	@echo "$(YELLOW)Press Ctrl+C to cancel, or Enter to continue...$(NC)"
	@read dummy
	docker-compose exec postgres psql -U sports_analytics -d sports_analytics_db -c "DROP SCHEMA IF EXISTS raw CASCADE; DROP SCHEMA IF EXISTS staging CASCADE; DROP SCHEMA IF EXISTS core CASCADE; DROP SCHEMA IF EXISTS features CASCADE; DROP SCHEMA IF EXISTS marts CASCADE; DROP SCHEMA IF EXISTS ml CASCADE;"
	$(MAKE) db-init
	@echo "$(GREEN)✓ Database reset complete!$(NC)"

# Shell Access
shell-etl: ## Open shell in ETL container
	docker-compose exec etl-runner /bin/bash

shell-dagster: ## Open shell in Dagster webserver container
	docker-compose exec dagster-webserver /bin/bash

# Testing
test: ## Run all tests
	@echo "$(BLUE)Running tests...$(NC)"
	docker-compose exec etl-runner pytest tests/ -v
	@echo "$(GREEN)✓ Tests complete!$(NC)"

test-unit: ## Run unit tests only
	docker-compose exec etl-runner pytest tests/unit/ -v

test-integration: ## Run integration tests only
	docker-compose exec etl-runner pytest tests/integration/ -v

# Status
status: ## Show status of all services
	@echo "$(BLUE)Service Status:$(NC)"
	@docker-compose ps

health: ## Check health of all services
	@echo "$(BLUE)Health Check:$(NC)"
	@docker-compose ps | grep healthy && echo "$(GREEN)✓ All services healthy$(NC)" || echo "$(YELLOW)⚠  Some services unhealthy$(NC)"

# Development
install-local: ## Install dependencies locally (for IDE support)
	pip install -r requirements.txt

format: ## Format Python code with black
	black etl/ ml/ dagster_home/ tests/

lint: ## Lint Python code with flake8
	flake8 etl/ ml/ dagster_home/ tests/

# Documentation
docs: ## Open project documentation
	@echo "$(BLUE)Opening documentation...$(NC)"
	@echo "README: ./README.md"
	@echo "API Setup: ./docs/API_SETUP.md"
	@echo "Data Dictionary: ./docs/DATA_DICTIONARY.md"
