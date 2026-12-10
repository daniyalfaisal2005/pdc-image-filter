#!/usr/bin/env bash
set -euo pipefail
python3 scripts/make_demo.py
python3 scripts/benchmark.py --input data/demo --trials 2 --output /tmp/pdc-smoke-results
python3 scripts/plot_results.py /tmp/pdc-smoke-results/raw.csv
xvfb-run -a python3 tests/gui_smoke.py
