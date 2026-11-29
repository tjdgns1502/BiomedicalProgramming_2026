import csv
from pathlib import Path
import json
from statistics import median

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

data = json.loads(Path("validation.json").read_text())
sizes = (1000, 5000, 50000, 250000)
c, t = np.loadtxt("groups.txt")
reference = data["5000"]
shift, (low, high) = reference["estimate"], reference["interval"]
draws = np.loadtxt("b5000-1.csv")
fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
for i, (group, color) in enumerate(zip((c, t), ("#176b72", "#a53862"))):
    axes[0].scatter(i + np.linspace(-.11, .11, len(group)), group, c=color, alpha=.85)
    axes[0].plot([i-.17, i+.17], [group.mean()] * 2, c="#222222", lw=2)
axes[0].set(xticks=[0, 1], xticklabels=["Control 1", "Test 1"], ylabel="Simulated values")
axes[1].hist(draws, bins=45, density=True, color="#279083", alpha=.68)
axes[1].axvline(0, color="gray", linestyle=":")
axes[1].axvspan(low, high, color="#176b72", alpha=.13)
axes[1].axvline(shift, color="#a53862", lw=2)
axes[1].set(xlabel="Test 1 − Control 1", ylabel="Bootstrap density",
            title=f"Difference {shift:.3f}  ·  95% BCa [{low:.3f}, {high:.3f}]")
fig.suptitle("Unpaired estimation | DABEST example, 5,000 resamples", weight="bold")
fig.savefig("estimation.png", dpi=180)

fig, ax = plt.subplots(figsize=(8, 3.7), layout="constrained")
for i, size in enumerate(sizes):
    case = data[str(size)]
    lo, hi = case["interval"]
    ax.plot([lo, hi], [i, i], color="#176b72", lw=3)
    ax.scatter(case["estimate"], i, c="#a53862", zorder=3)
ax.axvline(0, color="gray", linestyle=":")
ax.set(yticks=range(len(sizes)), yticklabels=[f"{n:,}" for n in sizes],
       ylabel="Resamples", xlabel="Mean difference", title="BCa interval endpoints by resample count")
fig.savefig("intervals.png", dpi=180)

with Path("performance.csv").open() as f:
    perf = list(csv.DictReader(f))
summary = []
fig, ax = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
for threads, color in [(1, "#176b72"), (4, "#a53862")]:
    timings, peaks = [], []
    for size in sizes:
        sel = [r for r in perf if int(r["threads"]) == threads and int(r["resamples"]) == size]
        times = [float(r["analysis_ms"]) for r in sel]
        peak = max(int(r["peak_rss_kib"]) for r in sel) / 1024
        timings.append(median(times))
        peaks.append(peak)
        summary.append(dict(resamples=size, threads=threads, analysis_ms=median(times),
                            min_analysis_ms=min(times), max_analysis_ms=max(times), peak_rss_mib=peak))
    ax[0].plot(sizes, timings, marker="o", color=color, label=f"{threads} thread(s)")
    ax[1].plot(sizes, peaks, marker="o", color=color)
ax[0].set(xscale="log", yscale="log", ylabel="Median analysis time (ms)")
ax[1].set(xscale="log", ylabel="Maximum peak RSS (MiB)")
for a in ax: a.set(xlabel="Resamples")
ax[0].legend()
fig.suptitle("Rust sequence vs. 4 threads · nine runs per case", weight="bold")
fig.savefig("performance.png", dpi=180)
Path("performance-summary.json").write_text(json.dumps(summary, indent=2)+"\n")
