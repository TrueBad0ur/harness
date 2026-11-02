#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHONPATH=app python3 -m harness.agent --trace runs/demo.jsonl
python3 scripts/verify_demo.py
