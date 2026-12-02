#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

source ./mint-tokens.sh
uv run ./fabric_resources.py
uv run ./create_silver_tables.py
uv run ./upload_data.py
uv run ./run_pipeline.py
uv run ./verify_pipeline.py
