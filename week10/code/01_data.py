"""CORTEX preprocessing as in the author repo (CORTEX-prepro.ipynb cells 3-9).

Input : data/raw/expression.bin (= expression_mRNA_17-Aug-2014.txt, placed by the user)
Output: output/cortex.npz, output/data_summary.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

WK = Path(__file__).resolve().parents[1]
OUT = WK / "output"
OUT.mkdir(exist_ok=True)

rows = [l.rstrip("\n").split("\t") for l in open(WK / "data/raw/expression.bin", encoding="utf-8")]
meta = {r[1]: r[2:] for r in rows[:10]}
genes = [r[0] for r in rows[11:]]
X = np.array([r[2:] for r in rows[11:]], dtype=np.int64).T  # cells x genes
level1 = np.array(meta["level1class"])
celltypes, labels = np.unique(level1, return_inverse=True)  # alphabetical codes 0..6 (repo celltypes array)

# top 558 genes by std of raw counts over all cells (repo prepro: np.std(X, axis=0).argsort()[-558:][::-1])
sel = np.std(X, axis=0).argsort()[-558:][::-1]
X = X[:, sel]
genes = np.array(genes)[sel]

idx = np.arange(X.shape[0])
idx_train, idx_test = train_test_split(idx, random_state=0)  # default test_size 0.25
X_train, X_test = X[idx_train], X[idx_test]
nnz = np.count_nonzero(X_train)
mask_frac = np.floor(0.1 * nnz) / X_train.size  # all chosen entries zeroed (repo cell-25 definition)

np.savez_compressed(OUT / "cortex.npz", X_train=X_train, X_test=X_test, c_train=labels[idx_train],
                    c_test=labels[idx_test], idx_train=idx_train, idx_test=idx_test, genes=genes,
                    celltypes=celltypes)
summ = pd.DataFrame([
    ("n_cells", X.shape[0]), ("n_genes_raw", len(rows) - 11), ("n_genes", X.shape[1]),
    ("n_train", len(idx_train)), ("n_test", len(idx_test)), ("nnz_train", nnz),
    ("mask_frac", mask_frac), ("train_density", nnz / X_train.size),
    ("log_lib_mean_train", np.log(X_train.sum(1)).mean()), ("log_lib_var_train", np.log(X_train.sum(1)).var()),
] + [(f"n_{c}", int((level1 == c).sum())) for c in celltypes], columns=["item", "value"])
summ.to_csv(OUT / "data_summary.csv", index=False)
print(summ.to_string(index=False))
