#!/usr/bin/env bash
# verify.sh weekNN - check weekNN/SPEC.md against weekNN/output/results.csv
# Prints one PASS/EXPLAINED/FAIL line per requirement, required output and target, then a summary.
# Exit 0 if VERDICT: PASS, else 1. Plain bash + POSIX awk (runs under mawk and gawk).
set -u
W="${1:-}"
if [ -z "$W" ]; then echo "usage: bash scripts/verify.sh weekNN"; exit 2; fi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WD="$ROOT/$W"
SPEC="$WD/SPEC.md"
RES="$WD/output/results.csv"

if [ ! -f "$SPEC" ]; then
  echo "FAIL      spec     $W/SPEC.md missing"
  echo "== summary: PASS=0 EXPLAINED=0 FAIL=1"
  echo "VERDICT: FAIL"
  exit 1
fi
RESIN="$RES"
[ -f "$RES" ] || RESIN=/dev/null

cd "$WD" || exit 1
awk -v resfile="$RESIN" -v resmissing="$([ -f "$RES" ] && echo 0 || echo 1)" '
function trim(s){ gsub(/^[ \t\r]+|[ \t\r]+$/, "", s); return s }
function unq(s){ s = trim(s); gsub(/^"|"$/, "", s); return trim(s) }
function isnum(s){ return s ~ /^[-+]?([0-9]+[.]?[0-9]*|[.][0-9]+)([eE][-+]?[0-9]+)?$/ }
function absv(x){ return x < 0 ? -x : x }
function out(st, kind, msg){ printf "%-9s %-8s %s\n", st, kind, msg; cnt[st]++ }
BEGIN{ cnt["PASS"]=0; cnt["EXPLAINED"]=0; cnt["FAIL"]=0; sec=""; ntgt=0; nxv=0; nreq=0; nout=0
  if (resmissing == 1) out("FAIL", "results", "output/results.csv missing - all targets fail")
}
# ---- results.csv: id,value,cause (cause has no commas; extra commas are folded into cause)
FILENAME == resfile {
  line = $0; sub(/\r$/, "", line)
  n = split(line, f, ",")
  id = unq(f[1]); if (id == "" || id == "id") next
  v = unq(f[2]); c = ""
  for (i = 3; i <= n; i++) c = c (i > 3 ? "," : "") f[i]
  val[id] = v; cause[id] = unq(c); has[id] = 1
  next
}
# ---- SPEC.md
{ sub(/\r$/, "") }
/^## / { s = tolower(trim(substr($0, 4)))
  if (s ~ /^requirements/) sec = "req"; else if (s ~ /^required outputs/) sec = "out"
  else if (s ~ /^targets/) sec = "tgt"; else sec = ""
  next }
sec == "req" && /^[ \t]*- \[[ xX]\]/ {
  nreq++; t = $0; sub(/^[ \t]*- \[[ xX]\][ \t]*/, "", t)
  if ($0 ~ /- \[[xX]\]/) out("PASS", "req", t); else out("FAIL", "req", t " (not ticked)")
  next }
sec == "out" && /^[ \t]*- / {
  p = $0; sub(/^[ \t]*- [ \t]*/, "", p); gsub(/`/, "", p); split(p, pp, /[ \t]/); p = pp[1]
  if (p == "") next
  nout++
  if (system("test -s \"" p "\"") == 0) out("PASS", "output", p); else out("FAIL", "output", p " (missing or empty)")
  next }
sec == "tgt" && /^[ \t]*\|/ {
  n = split($0, cl, "|")
  id = trim(cl[2]); src = trim(cl[3]); ref = trim(cl[4]); tol = trim(cl[5]); ty = tolower(trim(cl[6]))
  if (id == "" || tolower(id) == "id" || id ~ /^[-: ]+$/) next
  ntgt++; tid[ntgt] = id; tsrc[ntgt] = src; tref[ntgt] = ref; ttol[ntgt] = tol; ttyp[ntgt] = ty
  next }
END{
  if (nreq == 0) out("FAIL", "req", "no Requirements checkboxes found")
  if (nout == 0) out("FAIL", "output", "no Required outputs found")
  if (ntgt == 0) out("FAIL", "target", "no Targets rows found")
  for (k = 1; k <= ntgt; k++) {
    id = tid[k]; src = tsrc[k]; ty = ttyp[k]; tol = ttol[k]; ref = tref[k]
    if (src ~ /^xv:/) { nxv++; rid = trim(substr(src, 4))
      ref = (rid in has) ? val[rid] : "" }
    gsub(/[<%, ]/, "", ref)
    ours = (id in has) ? val[id] : ""
    cz = (id in has) ? cause[id] : ""
    info = sprintf("ref=%s ours=%s", (ref == "" ? "NA" : ref), (ours == "" ? "NA" : ours))
    if (!isnum(ours) || !isnum(ref)) {
      out("FAIL", "target", id " " info " diff=NA tol=" tol " type=" ty " src=" src \
          (isnum(ours) ? " (reference value not numeric)" : " (no numeric value in results.csv)"))
      continue }
    d = ours - ref
    if (ty == "abs")      { if (!isnum(tol)) tol = 0; ok = (absv(d) <= tol + 1e-12 * (absv(ref) > 1 ? absv(ref) : 1)) }
    else if (ty == "rel") { if (!isnum(tol)) tol = 0; ok = (absv(d) <= tol * absv(ref) + 1e-12 * (absv(ref) > 1 ? absv(ref) : 1)) }
    else if (ty == "lt")  { ok = (ours + 0 < ref + 0) }
    else { out("FAIL", "target", id " " info " (unknown type \"" ty "\")"); continue }
    msg = sprintf("%s %s diff=%.6g tol=%s type=%s src=%s", id, info, d, tol, ty, src)
    if (ok) out("PASS", "target", msg)
    else if (cz != "") out("EXPLAINED", "target", msg " cause=" cz)
    else out("FAIL", "target", msg)
  }
  if (ntgt > 0 && nxv == 0) out("FAIL", "target", "no xv: cross-validation row in Targets")
  printf "== summary: PASS=%d EXPLAINED=%d FAIL=%d\n", cnt["PASS"], cnt["EXPLAINED"], cnt["FAIL"]
  if (cnt["FAIL"] == 0) { print "VERDICT: PASS"; exit 0 } else { print "VERDICT: FAIL"; exit 1 }
}' "$RESIN" "$SPEC"
