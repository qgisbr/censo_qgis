#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "=== Testes JavaScript (index.html, ies.js, scripts/apps-script/Code.gs) ==="
node --test tests/*.test.mjs

echo ""
echo "=== Testes Python (scripts/relatorios e scripts/inep) ==="
python3 -m unittest discover -s tests -p "test_*.py" -v
