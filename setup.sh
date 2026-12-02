#!/usr/bin/env bash
set -euo pipefail


# Python packages
uv sync

# Fabric emulator
EMULATOR_DIR="fabric-emulator-repo"

if [ ! -d "$EMULATOR_DIR" ]; then
  git clone https://github.com/calvinchengx/fabric-emulator "$EMULATOR_DIR"
fi

cd "$EMULATOR_DIR"
make doctor
make up PROFILE=""
make status


