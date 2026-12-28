#!/usr/bin/env bash
# Run from repository root in the benchmark environment.
set -eu
d=experiments/alternatives
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
python "$d/trial.py" "$temp/images"
for v in 3.0.0 3.1.0 3.1.1 3.2.0 3.2.0.post1 3.2.1 3.2.2 3.2.3; do
    python -m pip install --only-binary=:all: --target "$temp/$v" "zxing-cpp==$v"
    PYTHONPATH="$temp/$v${PYTHONPATH:+:$PYTHONPATH}" python "$d/formats.py" "$temp/images" > "$temp/$v.csv"
done
python "$d/summarize.py" "$temp"/*.csv
