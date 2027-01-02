#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
python3 build_web.py
KPM_WEB_TEST=1 python3 test_kpm.py
for t in profile ui appearance fans setup; do node "tests/$t.cjs"; done
python3 tests/parking.py
python3 tests/lighting.py
python3 tests/eddy.py
python3 tests/lab.py
python3 tests/sound.py
python3 tests/studio.py
node tests/studio.cjs
python3 tests/deployment.py
python3 tests/web_route.py
python3 tests/release.py
node tests/mechanics.cjs
