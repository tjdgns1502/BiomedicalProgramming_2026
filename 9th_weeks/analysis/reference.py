import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import norm

SIZES = (1000, 5000, 50000, 250000)


def fixtures():
    rng = np.random.RandomState(9999)
    c = rng.normal(3, 0.4, 20)
    rng.normal(3.5, 0.75, 20)
    rng.normal(3.25, 0.4, 20)
    t = rng.normal(3.5, 0.5, 20)
    with Path("groups.csv").open("w", newline="") as file:
        csv.writer(file).writerows([["Control 1", "Test 1"], *zip(c, t)])
    np.savetxt("groups.txt", np.asarray([c, t]), fmt="%.17g")
    draw = np.random.RandomState(12345)
    indices = np.array([np.concatenate((draw.choice(20, 20), draw.choice(20, 20)))
                        for _ in range(max(SIZES))], dtype="<u4")
    indices.tofile("indices.bin")


def calculate(c, t, indices):
    estimate = t.mean() - c.mean()
    draws = t[indices[:, len(c):]].mean(axis=1) - c[indices[:, :len(c)]].mean(axis=1)
    jack = np.array([t.mean() - np.delete(c, i).mean() for i in range(len(c))]
                    + [np.delete(t, i).mean() - c.mean() for i in range(len(t))])
    delta = jack.mean() - jack
    probability = (draws < estimate).mean()
    if not 0 < probability < 1 or not np.any(delta):
        raise ValueError("BCa is undefined for degenerate data")
    bias = norm.ppf(probability)
    a = (delta ** 3).sum() / (6 * (delta ** 2).sum() ** 1.5)
    z = bias + norm.ppf([0.025, 0.975])
    adjusted = norm.cdf(bias + z / (1 - a * z))
    low, high = np.minimum((adjusted * len(draws)).astype(int), len(draws) - 1)
    bounds = np.sort(draws)[[low, high]]
    return dict(estimate=float(estimate), bias=float(bias), acceleration=float(a),
                ranks=[int(low), int(high)], interval=bounds.tolist()), draws


def verify():
    c, t = np.loadtxt("groups.txt")
    indices = np.fromfile("indices.bin", dtype="<u4").reshape(-1, 40)
    report = {}
    for size in SIZES:
        ref, draw = calculate(c, t, indices[:size])
        single, parallel = [np.loadtxt(f"b{size}-{threads}.csv") for threads in (1, 4)]
        np.testing.assert_array_equal(single, parallel)
        np.testing.assert_allclose(single, draw, rtol=0, atol=1e-12)
        for threads in (1, 4):
            fields = Path(f"b{size}-{threads}.txt").read_text().strip().split(",")
            assert [int(fields[5]), int(fields[6])] == ref["ranks"]
            expect = [ref["estimate"], ref["bias"], ref["acceleration"], *ref["interval"]]
            actual = [float(fields[i]) for i in (2, 3, 4, 7, 8)]
            np.testing.assert_allclose(actual, expect, rtol=0, atol=1e-12)
        report[size] = dict(**ref, max_draw_error=float(abs(single - draw).max()), first_three=draw[:3].tolist())
    published = report[5000]
    np.testing.assert_allclose([published["estimate"], *published["interval"]],
                              [0.480290, 0.205161, 0.773647], atol=5e-7, rtol=0)
    assert published["ranks"] == [145, 4893]
    report["shared_indices_sha256"] = hashlib.file_digest(open("indices.bin", "rb"), "sha256").hexdigest()
    Path("validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    {"fixtures": fixtures, "verify": verify}[sys.argv[1]]()
