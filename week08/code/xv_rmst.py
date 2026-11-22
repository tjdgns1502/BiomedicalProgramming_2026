"""xv_rmst.py - independent cross-validation of the C results in pure Python (standard library only).

Different construction from 02_rmst.c: KM is evaluated as a function S(t) on a grid of distinct times,
RMST is integrated piecewise from that function, A_j is integrated separately for each event time,
and normal quantiles/CDF come from statistics.NormalDist (not a hard-coded constant or erfc).
Reads data/example.csv; writes output/xv_main.csv (id,value).
"""
import csv
import math
from pathlib import Path
from statistics import NormalDist

W = Path(__file__).resolve().parents[1]
TAU = 24.0
N = NormalDist()
Z = N.inv_cdf(0.975)

rows = list(csv.DictReader(open(W / "data/example.csv")))
data = [(float(r["time"]), int(r["event"]), int(r["arm"])) for r in rows]


def km_table(obs):
    """Return list of (t, d, n_at_risk, S_after) at distinct event times."""
    times = sorted({t for t, e in obs if e == 1})
    out, s = [], 1.0
    for t in times:
        y = sum(1 for u, _ in obs if u >= t)
        d = sum(1 for u, e in obs if u == t and e == 1)
        s *= (y - d) / y
        out.append((t, d, y, s))
    return out


def surv(tab, t):
    s = 1.0
    for u, _, _, su in tab:
        if u <= t:
            s = su
        else:
            break
    return s


def integrate(tab, a, b):
    """Integral of KM from a to b."""
    cuts = [a] + [u for u, *_ in tab if a < u < b] + [b]
    return sum(surv(tab, lo) * (hi - lo) for lo, hi in zip(cuts, cuts[1:]))


def rmst(obs, tau):
    tab = km_table(obs)
    mu = integrate(tab, 0.0, tau)
    var = 0.0
    for t, d, y, _ in tab:
        if t <= tau and y > d:
            var += integrate(tab, t, tau) ** 2 * d / (y * (y - d))
    return mu, var


def diff(a, b):
    est, se = a[0] - b[0], math.sqrt(a[1] + b[1])
    return est, est - Z * se, est + Z * se, 2 * (1 - N.cdf(abs(est) / se))


def ratio(a, b):
    lr = math.log(a[0] / b[0])
    se = math.sqrt(a[1] / a[0] ** 2 + b[1] / b[0] ** 2)
    return math.exp(lr), math.exp(lr - Z * se), math.exp(lr + Z * se), 2 * (1 - N.cdf(abs(lr) / se))


g1 = [(t, e) for t, e, a in data if a == 1]
g0 = [(t, e) for t, e, a in data if a == 0]
tsrt = max(t for t, _ in g0)


def move(s):
    return [(s, 1) if (t == tsrt and e == 0) else (t, e) for t, e in g0]


r1 = rmst(g1, TAU)
m2 = rmst(move(TAU), TAU)
m1 = rmst(move(tsrt), TAU)
res = {
    "xv_rmst0_m2": m2[0],
    "xv_diff_m1_p": diff(r1, m1)[3],
    "xv_ratio_m2_hi": ratio(r1, m2)[2],
    "xv_conv_diff": diff(rmst(g1, tsrt), rmst(g0, tsrt))[0],
}
with open(W / "output/xv_main.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["id", "value"])
    for k, v in res.items():
        w.writerow([k, repr(v)])
for k, v in res.items():
    print(f"{k} = {v:.10f}")
