#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mode=${1:-all}
case "$mode" in all|cache|quality) ;; *) echo "Usage: bash run-a100.sh [all|cache|quality] [new-output-directory]" >&2; exit 2 ;; esac
output=${2:-"$root/runs/$(date -u +%Y%m%dT%H%M%SZ)-$mode"}
model=${VLLM_MODEL:-Qwen/Qwen3-4B-Instruct-2507}
vllm=${VLLM_BIN:-vllm}
repeats=${REPEATS:-6}
[[ "$repeats" =~ ^[1-9][0-9]*$ ]] || { echo "REPEATS must be a positive integer" >&2; exit 2; }
if [[ -v VLLM_API_KEY ]]; then
  echo "Unset VLLM_API_KEY for this private Unix socket run." >&2
  exit 2
fi
command -v "$vllm" >/dev/null
command -v uv >/dev/null
command -v curl >/dev/null
command -v setsid >/dev/null
if [[ -n "${MEASURE_GPU:-}" ]]; then
  command -v nvidia-smi >/dev/null
  nvidia-smi -i "$MEASURE_GPU" --query-gpu=memory.used --format=csv,noheader,nounits >/dev/null
fi
uv run --no-project "$root/replay.py" verify
mkdir -p -- "$(dirname -- "$output")"
mkdir -- "$output"
output=$(cd -- "$output" && pwd)
work=$(mktemp -d /tmp/week09-a100.XXXXXXXX)
socket="$work/api.sock"
pid=
monitor_pid=
stop_monitor() {
  if [[ -n "$monitor_pid" ]]; then
    kill -TERM "$monitor_pid" 2>/dev/null || true
    wait "$monitor_pid" 2>/dev/null || true
    monitor_pid=
  fi
}
stop_service() {
  if [[ -n "$pid" ]]; then
    kill -TERM -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
    pid=
  fi
  rm -f -- "$socket"
}
cleanup() { stop_monitor; stop_service; rmdir -- "$work"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
export VLLM_NO_USAGE_STATS=1
printf 'model=%s\nvllm=%s\ngpus=%s\ngpu_memory_utilization=%s\nrepeats=%s\n' "$model" "$("$vllm" --version | tail -1)" \
  "${CUDA_VISIBLE_DEVICES:-default}" "${GPU_MEMORY_UTILIZATION:-0.18}" "$repeats" > "$output/environment.txt"

run_phase() {
  local phase=$1 cache_flag=--enable-prefix-caching deadline replay_mode=$1
  if [[ "$phase" == off ]]; then cache_flag=--no-enable-prefix-caching; fi
  if [[ "$phase" == on && "$mode" == cache ]]; then replay_mode=on-cache; fi
  if [[ -n "${MEASURE_GPU:-}" ]]; then
    nvidia-smi -i "$MEASURE_GPU" --query-gpu=memory.used --format=csv,noheader,nounits > "$output/gpu-$phase-before.txt"
    nvidia-smi -i "$MEASURE_GPU" --query-gpu=timestamp,memory.used --format=csv,noheader,nounits \
      --loop-ms=500 > "$output/gpu-$phase-samples.csv" &
    monitor_pid=$!
  fi
  setsid "$vllm" serve "$model" --served-model-name paper-review --uds "$socket" \
    --gpu-memory-utilization "${GPU_MEMORY_UTILIZATION:-0.18}" --max-model-len 4096 \
    --max-num-seqs 1 --max-num-batched-tokens 2048 --enable-chunked-prefill \
    --enforce-eager --generation-config vllm --enable-prompt-tokens-details "$cache_flag" \
    > "$output/server-$phase.log" 2>&1 &
  pid=$!
  deadline=$((SECONDS + ${STARTUP_TIMEOUT:-600}))
  until curl -fsS --max-time 2 --unix-socket "$socket" http://localhost/v1/models >/dev/null 2>&1; do
    if (( SECONDS >= deadline )) || ! kill -0 "$pid" 2>/dev/null; then
      tail -n 35 "$output/server-$phase.log" >&2
      return 1
    fi
    sleep 2
  done
  uv run --no-project "$root/replay.py" "$replay_mode" --socket "$socket" --output "$output" --repeats "$repeats"
  stop_monitor
  stop_service
  if [[ -n "${MEASURE_GPU:-}" ]]; then
    nvidia-smi -i "$MEASURE_GPU" --query-gpu=memory.used --format=csv,noheader,nounits > "$output/gpu-$phase-after.txt"
  fi
}
if [[ "$mode" == all || "$mode" == cache ]]; then
  run_phase off
  run_phase on
else
  run_phase quality
fi
uv run --no-project "$root/replay.py" summarize --output "$output"
printf '\nResults saved to %s\n' "$output"
