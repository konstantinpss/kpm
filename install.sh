#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID -ne 0 ]] || { echo "Запусти от pi без sudo"; exit 1; }
python3 -B test_kpm.py
python3 -B install.py "$@"
