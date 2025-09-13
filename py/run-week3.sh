#!/usr/bin/env bash
set -e
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# build cpp extension
pushd ../cpp > /dev/null
mkdir -p build && cd build
cmake ..
cmake --build . --config Release
popd > /dev/null

python3 design_and_run.py --outdir ../benchmarks/week3 --block 1024
