"""Cross-validation with scvi-tools (current official PyTorch scVI), settings matched to the repo.

Same cortex.npz split. Differences that scvi-tools does not expose are kept and reported:
epoch = one shuffled pass (18 steps, 4,500 total) instead of 16 with-replacement draws;
default PyTorch init; FCLayers order Linear-BN-ReLU-Dropout.
Writes output/scvitools/seed{s}_history.csv and output/scvitools/summary.csv.
"""
import sys
from pathlib import Path

import anndata
import numpy as np
import pandas as pd
import scvi
import torch
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score as ARI
from sklearn.metrics import normalized_mutual_info_score as NMI
from sklearn.metrics import silhouette_score

torch.set_num_threads(2)
WK = Path(__file__).resolve().parents[1]
OUT = WK / "output" / "scvitools"
OUT.mkdir(parents=True, exist_ok=True)
d = np.load(WK / "output" / "cortex.npz", allow_pickle=True)
c_train = d["c_train"]
seeds = [int(s) for s in sys.argv[1:]] or [0, 1, 2]
MODEL = dict(n_hidden=128, n_latent=10, n_layers=1, dropout_rate=0.1, dispersion="gene",
             gene_likelihood="zinb", use_observed_lib_size=False)
PLAN = dict(lr=4e-4, eps=0.01, weight_decay=0.0, n_epochs_kl_warmup=400)


def fit(X, epochs):
    ad = anndata.AnnData(X=X.astype(np.float32))
    scvi.model.SCVI.setup_anndata(ad)
    m = scvi.model.SCVI(ad, **MODEL)
    m.train(max_epochs=epochs, batch_size=128, train_size=1.0, accelerator="cpu",
            early_stopping=False, plan_kwargs=PLAN, enable_progress_bar=False)
    return m, ad


rows = []
for s in seeds:
    scvi.settings.seed = s
    m, ad_tr = fit(d["X_train"], 250)
    # scvi-tools 1.5.2 logs elbo_train (unweighted -ELBO per cell), reconstruction_loss_train, kl_local_train
    h = pd.concat([v.rename(columns=lambda c: k) for k, v in m.history.items() if k.endswith("_train")], axis=1)
    h.to_csv(OUT / f"seed{s}_history.csv")
    ad_te = anndata.AnnData(X=d["X_test"].astype(np.float32))
    scvi.model.SCVI.setup_anndata(ad_te)
    # get_elbo returns +ELBO as a tensor; get_reconstruction_error returns the positive NLL term
    r = dict(seed=s, test_elbo_amort=-float(m.get_elbo(adata=ad_te)), train_nelbo=-float(m.get_elbo(adata=ad_tr)),
             final_elbo_train=float(h["elbo_train"].iloc[-1]),
             test_rec_amort=float(m.get_reconstruction_error(adata=ad_te)["reconstruction_loss"]))
    z = m.get_latent_representation(adata=ad_tr, give_mean=False)
    pred = KMeans(7, n_init=200, random_state=s).fit_predict(z)
    r.update(sil_k7=silhouette_score(z, c_train), nmi_k7=NMI(c_train, pred), ari_k7=ARI(c_train, pred))
    # imputation: same corruption RNG as the Pyro run of this seed
    X0 = d["X_train"].astype(np.float32).copy()
    i, j = np.nonzero(X0)
    ix = np.random.RandomState(2000 + s).choice(len(i), int(np.floor(0.1 * len(i))), replace=False)
    X0[i[ix], j[ix]] = 0.0
    m2, ad0 = fit(X0, 200)
    rate = m2.get_normalized_expression(adata=ad0, library_size="latent", n_samples=1, return_numpy=True)
    r["imp_l1"] = float(np.median(np.abs(rate[i[ix], j[ix]] - d["X_train"][i[ix], j[ix]])))
    rows.append(r)
    print({k: round(float(v), 4) for k, v in r.items()})
pd.DataFrame(rows).to_csv(OUT / "summary.csv", index=False)
