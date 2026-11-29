#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
export MPLCONFIGDIR="$PWD/matplotlib-cache"
py=(uv run --no-project --python "${BCA_PYTHON:-$PWD/pyenv/bin/python}")
rustc_bin="${RUSTC:-rustc}"
"$rustc_bin" -O --edition 2024 bca.rs -o bca
"$rustc_bin" --version > environment.txt
lscpu | awk -F: '/^Model name:|^CPU\(s\):/ {print}' >> environment.txt
"${py[@]}" reference.py fixtures
"${py[@]}" edge.py
printf 'resamples,threads,repeat,analysis_ms,wall_s,peak_rss_kib\n' > performance.csv
for size in 1000 5000 50000 250000; do
    for threads in 1 4; do
        ./bca groups.txt indices.bin "$size" "$threads" "b$size-$threads.csv" > "b$size-$threads.txt"
    done
    for rep in {1..9}; do
        if ((rep % 2)); then order=(1 4); else order=(4 1); fi
        for threads in "${order[@]}"; do
            row=$(/usr/bin/time -f '%e,%M' -o .process-usage ./bca groups.txt indices.bin "$size" "$threads")
            printf '%s,%s,%s,%s,%s\n' "$size" "$threads" "$rep" "${row##*,}" "$(< .process-usage)" >> performance.csv
        done
    done
done
"${py[@]}" reference.py verify
"${py[@]}" figures.py
