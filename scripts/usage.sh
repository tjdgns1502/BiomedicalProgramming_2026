#!/usr/bin/env bash
# usage.sh weekNN start|end
#   start: write current time (ISO 8601 with offset) to weekNN/.usage_start; keep an existing one (resume).
#   end:   sum Claude Code token usage for this workspace since start and append one row to USAGE.md.
# Transcripts: ~/.claude/projects/<slug>/**/*.jsonl (incl. subagents); <slug> = absolute workspace path with every
# non-alphanumeric character replaced by "-". Override the directory with USAGE_TRANSCRIPT_DIR (tests only).
# Only timestamp, message.id, requestId and message.usage are parsed; transcript content is never printed.
set -eu
W="${1:-}"; MODE="${2:-}"
if [ -z "$W" ] || { [ "$MODE" != start ] && [ "$MODE" != end ]; }; then
  echo "usage: bash scripts/usage.sh weekNN start|end"; exit 2
fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STAMP="$ROOT/$W/.usage_start"

if [ "$MODE" = start ]; then
  mkdir -p "$ROOT/$W"
  if [ -s "$STAMP" ]; then
    echo "usage start kept: $(cat "$STAMP") ($W/.usage_start exists)"
  else
    date +%Y-%m-%dT%H:%M:%S%:z > "$STAMP"
    echo "usage start set: $(cat "$STAMP")"
  fi
  exit 0
fi

if [ ! -s "$STAMP" ]; then echo "ERROR: $W/.usage_start missing; run: bash scripts/usage.sh $W start"; exit 1; fi

ROOT="$ROOT" W="$W" STAMP="$STAMP" python3 - <<'PY'
import json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path

root, week = os.environ["ROOT"], os.environ["W"]
start = datetime.fromisoformat(open(os.environ["STAMP"]).read().strip())
now = datetime.now(timezone.utc).astimezone()
slug = re.sub(r"[^A-Za-z0-9]", "-", root)
tdir = Path(os.environ.get("USAGE_TRANSCRIPT_DIR") or Path.home() / ".claude" / "projects" / slug)

keys = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
sums = dict.fromkeys(keys, 0)
seen = set()
nfiles = 0
files = sorted(tdir.rglob("*.jsonl")) if tdir.is_dir() else []
for f in files:
    try:
        if f.stat().st_mtime < start.timestamp():
            continue
    except OSError:
        continue
    used = False
    with open(f, encoding="utf-8", errors="replace") as fh:
        for ln, line in enumerate(fh):
            if '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            msg = d.get("message") if isinstance(d.get("message"), dict) else {}
            u = msg.get("usage")
            ts = d.get("timestamp")
            if not isinstance(u, dict) or not ts:
                continue
            try:
                t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except ValueError:
                continue
            if not (start < t <= now):
                continue
            mid, rid = msg.get("id"), d.get("requestId")
            key = (mid, rid) if (mid or rid) else (str(f), ln)
            if key in seen:
                continue
            seen.add(key)
            used = True
            for k in keys:
                v = u.get(k)
                if isinstance(v, int):
                    sums[k] += v
    nfiles += used

total = sum(sums.values())
secs = int((now - start).total_seconds())
elapsed = f"{secs // 3600}h{secs % 3600 // 60:02d}m"
structure = "TBD"
plan = Path(root, week, "PLAN.md")
if plan.is_file():
    for line in plan.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"\s*\**Structure:\**\s*([A-D](?:\s*\+\s*[A-D])*)", line)
        if m:
            structure = re.sub(r"\s+", "", m.group(1)); break

s_iso = start.isoformat(timespec="seconds"); e_iso = now.isoformat(timespec="seconds")
print(f"start       {s_iso}")
print(f"end         {e_iso}")
print(f"elapsed     {elapsed}")
print(f"transcripts {nfiles} (dir {'found' if tdir.is_dir() else 'NOT FOUND'}: {tdir})")
print(f"responses   {len(seen)}")
for k, lab in zip(keys, ("input", "output", "cache write", "cache read")):
    print(f"{lab:<12}{sums[k]:,}")
print(f"total       {total:,}")

usage = Path(root, "USAGE.md")
if not usage.exists():
    usage.write_text("# USAGE\n\nRows are appended only by scripts/usage.sh.\n\n"
                     "| week | structure | start | end | elapsed | input | output | cache write | cache read | total | notes |\n"
                     "|---|---|---|---|---|---|---|---|---|---|---|\n", encoding="utf-8")
row = (f"| {week} | {structure} | {s_iso} | {e_iso} | {elapsed} | {sums[keys[0]]} | {sums[keys[1]]} | "
       f"{sums[keys[2]]} | {sums[keys[3]]} | {total} | {nfiles} transcripts, {len(seen)} responses |\n")
with open(usage, "a", encoding="utf-8") as fh:
    fh.write(row)
print(f"appended USAGE.md row for {week}")
PY
