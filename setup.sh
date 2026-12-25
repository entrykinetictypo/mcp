#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r requirements-vocal.txt
npm install --ignore-scripts
.venv/bin/python -m playwright install chromium
if [[ "${1:-}" == "--register" ]]; then
  .venv/bin/python register.py "${@:2}"
  codex mcp list
fi
