"""Cause check for mask_frac (ours 0.070771 vs repo 0.070871 -> repo train nnz in [890970, 890979]).

H1 gene set: is the 558/559 std boundary a near-tie, and would swapping boundary genes move nnz by ~1260?
H2 cell set: how much does train nnz vary across train_test_split seeds; is a 1260 gap typical of a
   different set of train cells (different split or cell order)?
Writes output/chk_mask_frac.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

WK = Path(__file__).resolve().parents[1]
rows = [l.rstrip("\n").split("\t") for l in open(WK / "data/raw/expression.bin", encoding="utf-8")]
X = np.array([r[2:] for r in rows[11:]], dtype=np.int64).T
sd = np.std(X, axis=0)
order = sd.argsort()[::-1]
sel = order[:558]
idx_tr, _ = train_test_split(np.arange(X.shape[0]), random_state=0)
nnz0 = np.count_nonzero(X[np.ix_(idx_tr, sel)])
out = [("nnz_train_ours", nnz0), ("repo_nnz_low", 890970), ("gap_to_repo", 890970 - nnz0)]
# H1
out += [("sd_rank558", sd[order[557]]), ("sd_rank559", sd[order[558]]),
        ("sd_rel_gap_558_559", (sd[order[557]] - sd[order[558]]) / sd[order[557]])]
nnz_gene = np.count_nonzero(X[idx_tr], axis=0)
swaps = [nnz_gene[order[558 + k]] - nnz_gene[order[557 - m]] for k in range(5) for m in range(5)]
out += [("max_abs_nnz_change_swap_boundary_5x5", int(np.max(np.abs(swaps))))]
# H2
nn = np.array([np.count_nonzero(X[np.ix_(train_test_split(np.arange(X.shape[0]), random_state=s)[0], sel)])
               for s in range(500)])
out += [("nnz_split_sd_500seeds", nn.std()), ("nnz_split_min", nn.min()), ("nnz_split_max", nn.max()),
        ("n_seeds_matching_repo_floor", int(np.sum(np.floor(0.1 * nn) == 89097)))]
df = pd.DataFrame(out, columns=["item", "value"])
df.to_csv(WK / "output" / "chk_mask_frac.csv", index=False)
print(df.to_string(index=False))
