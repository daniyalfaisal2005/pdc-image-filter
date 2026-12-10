#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "Installing Ubuntu dependencies (sudo may ask for your password)..."
sudo apt-get update
sudo apt-get install -y build-essential python3 python3-tk python3-pil python3-pil.imagetk python3-matplotlib
make
python3 scripts/make_demo.py
make test
echo "Ready. Launch with: bash run_gui.sh"
echo "Offline demo images are in data/demo. DIV2K is downloaded separately."
