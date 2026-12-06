"""Cause check H1 for test_nll: is our data the repo's benchmark data, and where does our scVI sit
relative to a method whose held-out score the repo printed for the same split?

Repo CORTEX-prepro cell-16: FactorAnalysis(10).fit(log1p(X_train)); score = FA.score(log1p(X_test))
- mean(sum(log1p(X_test))) (Jacobian of log1p) -> printed -1304.09774005.
The repo's results/log-likelihood.ipynb lists FA 1282.89, ZINB-WaVE 1205.74, scVI 1196.37 (another run).
Writes output/chk_test_nll.csv.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.decomposition import FactorAnalysis

WK = Path(__file__).resolve().parents[1]
d = np.load(WK / "output" / "cortex.npz", allow_pickle=True)
ytr, yte = np.log1p(d["X_train"].astype(float)), np.log1p(d["X_test"].astype(float))
fa = FactorAnalysis(n_components=10, random_state=0).fit(ytr)
fa_score = fa.score(yte) - np.mean(np.sum(yte, axis=-1))
py = pd.concat([pd.read_csv(f) for f in sorted((WK / "output" / "pyro").glob("seed[0-9]_summary.csv"))])
rows = [("fa_heldout_score_ours", fa_score), ("fa_heldout_score_repo_prepro", -1304.09774005),
        ("fa_rel_diff_pct", (fa_score + 1304.09774005) / 1304.09774005 * 100),
        ("fa_nll_repo_results_nb", 1282.89), ("scvi_nll_repo_results_nb", 1196.3695),
        ("pyro_test_nll_mean", py.test_nll.mean()), ("pyro_test_nll_min_seed", py.test_nll.min()),
        ("pyro_marg_nll_is_mean", -py.test_marg_ll_is.mean()),
        ("pyro_minus_fa_ours", py.test_nll.mean() + fa_score),
        ("repo_results_scvi_minus_fa", 1196.3695 - 1282.89)]
df = pd.DataFrame(rows, columns=["item", "value"])
df.to_csv(WK / "output" / "chk_test_nll.csv", index=False)
print(df.to_string(index=False))
