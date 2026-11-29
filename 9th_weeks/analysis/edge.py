from itertools import product
from pathlib import Path
import subprocess
import numpy as np

Path("edge-groups.txt").write_text("0 0\n0 1 5\n")
np.asarray(list(product(range(2), range(2), range(3), range(3), range(3))),
           dtype="<u4").tofile("edge-indices.bin")
command = ["./bca", "edge-groups.txt", "edge-indices.bin", "108"]
for threads in ("1", "4"):
    fields = subprocess.check_output([*command, threads], text=True).strip().split(",")
    assert float(fields[2]) == 2.0
    assert fields[5:7] == ["1", "102"]
    np.testing.assert_allclose([float(fields[i]) for i in (3, 4, 7, 8)],
                               [-.23421919391461968, .05727026612409094, 0, 11 / 3],
                               atol=1e-12, rtol=0)
Path("edge-groups.txt").write_text("2 2\n3 3 3\n")
bad = subprocess.run([*command, "1"], capture_output=True, text=True)
assert bad.returncode != 0 and "Degenerate" in bad.stderr
Path("edge-groups.txt").write_text("0 0\n0 1 5\n")
np.asarray([[2, 0, 0, 0, 0], [0, 0, 0, 0, 0]], dtype="<u4").tofile("bad.bin")
bad = subprocess.run(["./bca", "edge-groups.txt", "bad.bin", "2", "1"], capture_output=True, text=True)
assert bad.returncode != 0 and "exceeds" in bad.stderr
Path("edge-checks.txt").write_text("PASS: unequal sizes + exact ties (108 exhaustive draws), constant-groups degeneration, out-of-range index\n")
