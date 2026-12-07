"""Cause check H2 for test_nll: undertraining. Seed 0 trained 1000 epochs instead of 250
(02_train.py --seed 0 --epochs 1000 --imp_epochs 1 --tag _e1000; KL weight reaches 1 at epoch 400).
Summarises the amortised test -ELBO trajectory and the test-time NLL. Writes output/chk_long_training.csv.
"""
from pathlib import Path

import pandas as pd

P = Path(__file__).resolve().parents[1] / "output" / "pyro"
h = pd.read_csv(P / "seed0_e1000_history.csv")
s = pd.read_csv(P / "seed0_e1000_summary.csv").iloc[0]
s250 = pd.read_csv(P / "seed0_summary.csv").iloc[0]
rows = [(f"test_nelbo_ep{e}", h.loc[h.epoch == e, "test_nelbo"].iloc[0]) for e in (249, 399, 499, 749, 999)]
rows += [("test_nelbo_min_1000", h.test_nelbo.min()), ("epoch_of_min", int(h.test_nelbo.idxmin())),
         ("test_elbo_amort_e1000", s.test_elbo_amort), ("test_nll_tt_e1000", s.test_nll),
         ("test_marg_nll_is_e1000", -s.test_marg_ll_is), ("train_nelbo_e1000", s.train_nelbo),
         ("test_nll_tt_e250_same_seed", s250.test_nll), ("gap_to_repo_pct_e1000", (s.test_nll / 1196.3695 - 1) * 100),
         ("nmi_k7_e1000", s.nmi_k7), ("ari_k7_e1000", s.ari_k7), ("sil_k7_e1000", s.sil_k7)]
df = pd.DataFrame(rows, columns=["item", "value"])
df.to_csv(P.parent / "chk_long_training.csv", index=False)
print(df.to_string(index=False))
