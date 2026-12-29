#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID -ne 0 ]] || { echo "Запустите установщик от имени пользователя Klipper без sudo"; exit 1; }
python3 -B test_kpm.py
python3 -B install.py "$@"
