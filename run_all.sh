#!/usr/bin/env bash
set -euo pipefail
python src/generate_data.py
(cd dbt && dbt build --profiles-dir .)
python src/ab_analysis.py
python -m pytest -q
