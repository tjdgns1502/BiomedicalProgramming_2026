#!/usr/bin/env bash
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mode=${1:-all}
case "$mode" in all|quality) ;; *) echo "Usage: bash run-a100.sh [all|quality] [new-output-directory]" >&2; exit 2 ;; esac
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
uv run --no-project "$root/replay.py" verify
mkdir -p -- "$(dirname -- "$output")"
mkdir -- "$output"
output=$(cd -- "$output" && pwd)
work=$(mktemp -d /tmp/week09-a100.XXXXXXXX)
socket="$work/api.sock"
pid=
stop_service() {
  if [[ -n "$pid" ]]; then
    kill -TERM -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
    pid=
  fi
  rm -f -- "$socket"
}
cleanup() { stop_service; rmdir -- "$work"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
export VLLM_NO_USAGE_STATS=1
printf 'model=%s\nvllm=%s\ngpus=%s\ngpu_memory_utilization=%s\nrepeats=%s\n' "$model" "$("$vllm" --version | tail -1)" \
  "${CUDA_VISIBLE_DEVICES:-default}" "${GPU_MEMORY_UTILIZATION:-0.18}" "$repeats" > "$output/environment.txt"

run_phase() {
  local phase=$1 cache_flag=--enable-prefix-caching deadline
  if [[ "$phase" == off ]]; then cache_flag=--no-enable-prefix-caching; fi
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
  uv run --no-project "$root/replay.py" "$phase" --socket "$socket" --output "$output" --repeats "$repeats"
  stop_service
}
if [[ "$mode" == all ]]; then
  run_phase off
  run_phase on
else
  run_phase quality
fi
uv run --no-project "$root/replay.py" summarize --output "$output"
printf '\nResults saved to %s\n' "$output"
