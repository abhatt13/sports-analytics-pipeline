#!/bin/bash
# Helper script to run dbt with environment variables from .env file

# Load environment variables from parent directory .env file
set -a
source ../.env
set +a

# Run dbt with any arguments passed to this script
dbt "$@"
