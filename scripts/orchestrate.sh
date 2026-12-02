set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

source ./scripts/mint-tokens.sh
uv run ./scripts/fabric_resources.py
uv run ./scripts/create_tables.py
uv run ./scripts/upload_data.py
uv run ./scripts/run_pipeline.py
uv run ./scripts/verify_mvp.py