#!/bin/bash

set -e

python init_db.py

python seed_demo_data.py

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
