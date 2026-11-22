"""03_results.py - assemble output/results.csv (one row per SPEC target id) and output/rmst_table.csv.

Values come from output/c_main.csv (C), output/xv_main.csv (Python xv) and output/sweep.csv (C tail sweep).
CAUSES holds mismatch causes found in step (5); empty when none.
"""
import csv
import re
from pathlib import Path

W = Path(__file__).resolve().parents[1]
CAUSES: dict[str, str] = {}


def kv(p):
    return {r["id"]: float(r["value"]) for r in csv.DictReader(open(W / p))}


c = kv("output/c_main.csv")
x = kv("output/xv_main.csv")
sw = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(W / "output/sweep.csv"))]
vals = dict(c)
vals.update(x)
vals["claim_m1_max_diff"] = max(r["diff"] for r in sw) - c["diff_m1"]
vals["claim_m2_min_diff"] = c["diff_m2"] - min(r["diff"] for r in sw)
vals["claim_m1_min_p"] = c["diff_m1_p"] - min(r["diff_p"] for r in sw)
vals["claim_m2_max_p"] = max(r["diff_p"] for r in sw) - c["diff_m2_p"]

spec = (W / "SPEC.md").read_text(encoding="utf-8")
tsec = spec.split("## Targets", 1)[1].split("\n## ", 1)[0]
ids = [m.group(1) for m in re.finditer(r"^\|\s*([a-z][a-z0-9_]*)\s*\|", tsec, re.M) if m.group(1) != "id"]
missing = [i for i in ids if i not in vals]
with open(W / "output/results.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "value", "cause"])
    for i in ids:
        w.writerow([i, repr(vals[i]) if i in vals else "", CAUSES.get(i, "").replace(",", ";")])

# two-group RMST comparison table (ours, C)
rows = [
    ("Conventional", c["tau_srt"], c["conv_rmst1"], c["conv_rmst1_se"], c["conv_rmst0"], c["conv_rmst0_se"],
     "conv_diff", "conv_ratio"),
    ("Method 1", 24.0, c["rmst1"], c["rmst1_se"], c["rmst0_m1"], c["rmst0_m1_se"], "diff_m1", "ratio_m1"),
    ("Method 2", 24.0, c["rmst1"], c["rmst1_se"], c["rmst0_m2"], c["rmst0_m2_se"], "diff_m2", "ratio_m2"),
]
with open(W / "output/rmst_table.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["method", "tau", "rmst_arm1", "se_arm1", "rmst_arm0", "se_arm0", "diff", "diff_lo", "diff_hi",
                "diff_p", "ratio", "ratio_lo", "ratio_hi", "ratio_p"])
    for m, tau, a, sa, b, sb, d, r in rows:
        w.writerow([m, tau, a, sa, b, sb] + [c[d + s] for s in ("", "_lo", "_hi", "_p")]
                   + [c[r + s] for s in ("", "_lo", "_hi", "_p")])
print(f"results.csv rows={len(ids)} missing={missing}")
print(f"claims: m1_max_diff={vals['claim_m1_max_diff']:.3g} m2_min_diff={vals['claim_m2_min_diff']:.3g} "
      f"m1_min_p={vals['claim_m1_min_p']:.3g} m2_max_p={vals['claim_m2_max_p']:.3g}")
