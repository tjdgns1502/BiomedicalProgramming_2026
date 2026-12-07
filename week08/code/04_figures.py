"""04_figures.py - fig_km_area.png (KM curves, area up to tau) and fig_tail_sweep.png (tail assumption sweep)."""
import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W = Path(__file__).resolve().parents[1]
TAU = 24.0
steps = {}
for r in csv.DictReader(open(W / "output/km_steps.csv")):
    steps.setdefault(r["curve"], []).append((float(r["time"]), float(r["surv"])))
data = [(float(r["time"]), int(r["event"]), int(r["arm"])) for r in csv.DictReader(open(W / "data/example.csv"))]
c = {r["id"]: float(r["value"]) for r in csv.DictReader(open(W / "output/c_main.csv"))}
tsrt = c["tau_srt"]


def xy(pts):
    xs, ys = [0.0], [1.0]
    for t, s in pts[1:]:
        xs += [t, t]; ys += [ys[-1], s]
    return xs, ys


fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, dpi=130)
for ax, lab0, name in ((axes[0], "arm0_m1", "Method 1"), (axes[1], "arm0_m2", "Method 2")):
    x1, y1 = xy(steps["arm1"]); x0, y0 = xy(steps[lab0])
    ax.fill_between(x1, y1, step=None, alpha=0.18, color="#2f6fb2", label=f"arm 1 RMST {c['rmst1']:.2f}")
    ax.fill_between(x0, y0, step=None, alpha=0.25, color="#c2410c",
                    label=f"arm 0 RMST {c['rmst0_m1' if lab0.endswith('m1') else 'rmst0_m2']:.2f}")
    ax.plot(x1, y1, color="#2f6fb2", lw=2, label="arm 1 (treat)")
    xo, yo = xy(steps["arm0_obs"])
    ax.plot(xo, yo, color="#c2410c", lw=2, label="arm 0 (control, observed)")
    ax.plot(x0, y0, color="#c2410c", lw=1.2, ls="--", label=f"arm 0 under {name}")
    for arm, col, curve in ((1, "#2f6fb2", "arm1"), (0, "#c2410c", "arm0_obs")):
        for t, e, a in data:
            if a == arm and e == 0 and t <= TAU:
                s = [sv for tt, sv in steps[curve] if tt <= t][-1]
                ax.plot(t, s, "|", color=col, ms=9, mew=1.5)
    ax.axvline(TAU, color="gray", ls=":", lw=1); ax.axvline(tsrt, color="gray", ls=":", lw=1)
    ax.text(TAU, 1.02, "tau=24", ha="center", fontsize=8); ax.text(tsrt, 1.02, f"tau_srt={tsrt}", ha="center", fontsize=8)
    ax.set_title(f"{name}: area up to tau = RMST"); ax.set_xlabel("time"); ax.set_xlim(0, 27); ax.set_ylim(0, 1.08)
    ax.legend(fontsize=7, loc="lower left")
axes[0].set_ylabel("survival probability (KM)")
fig.tight_layout(); fig.savefig(W / "output/fig_km_area.png"); plt.close(fig)

sw = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(W / "output/sweep.csv"))]
s = [r["s"] for r in sw]
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), dpi=130)
axes[0].fill_between(s, [r["diff_lo"] for r in sw], [r["diff_hi"] for r in sw], alpha=0.2, color="#2f6fb2")
axes[0].plot(s, [r["diff"] for r in sw], color="#2f6fb2"); axes[0].axhline(0, color="gray", lw=0.8)
axes[0].set_title("RMST difference (95% CI)")
axes[1].fill_between(s, [r["ratio_lo"] for r in sw], [r["ratio_hi"] for r in sw], alpha=0.2, color="#1d7a46")
axes[1].plot(s, [r["ratio"] for r in sw], color="#1d7a46"); axes[1].axhline(1, color="gray", lw=0.8)
axes[1].set_title("RMST ratio (95% CI)")
axes[2].plot(s, [r["diff_p"] for r in sw], label="difference p", color="#2f6fb2")
axes[2].plot(s, [r["ratio_p"] for r in sw], label="ratio p", color="#1d7a46")
axes[2].axhline(0.05, color="#b42318", ls="--", lw=0.8, label="0.05"); axes[2].legend(fontsize=8)
axes[2].set_title("two-sided p value")
fig.supxlabel("assumed event time s of the censored case at tau_srt (Method 1: s = 14.9, Method 2: s = 24)", fontsize=9)
fig.tight_layout(); fig.savefig(W / "output/fig_tail_sweep.png"); plt.close(fig)
print("figures written: output/fig_km_area.png output/fig_tail_sweep.png")
