#!/usr/bin/env bash
set -e

# Change directory to the repository folder
cd "$(dirname "$0")"

# Activate virtual environment if present
if [ -d ".venv" ]; then
    source .venv/bin/activate
elif [ -d "venv" ]; then
    source venv/bin/activate
fi

# Run the ETL pipeline
python etl.py
