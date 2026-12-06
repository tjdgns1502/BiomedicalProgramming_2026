"""Train the Pyro scVI on CORTEX with the repo's protocol; one seed per process.

usage: python code/02_train.py --seed 0 [--epochs 250] [--tt_epochs 1000] [--imp_epochs 200]
Writes output/pyro/seed{s}_history.csv, seed{s}_tt_history.csv, seed{s}_summary.csv
(+ seed0_latent.npy, seed0_tsne.csv for the figures).
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyro
import torch
from pyro.infer import SVI, TraceMeanField_ELBO
from pyro.optim import Adam
from sklearn.cluster import KMeans
from sklearn.manifold import TSNE
from sklearn.metrics import adjusted_rand_score as ARI
from sklearn.metrics import normalized_mutual_info_score as NMI
from sklearn.metrics import silhouette_score

sys.path.insert(0, str(Path(__file__).parent))
from scvi_pyro import PyroSCVI, set_seed, zinb  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--epochs", type=int, default=250)
ap.add_argument("--tt_epochs", type=int, default=1000)
ap.add_argument("--imp_epochs", type=int, default=200)
ap.add_argument("--tag", default="")
a = ap.parse_args()
torch.set_num_threads(1)

WK = Path(__file__).resolve().parents[1]
OUT = WK / "output" / "pyro"
OUT.mkdir(parents=True, exist_ok=True)
pre = str(OUT / f"seed{a.seed}{a.tag}_")
d = np.load(WK / "output" / "cortex.npz", allow_pickle=True)
Xtr = torch.tensor(d["X_train"], dtype=torch.float32)
Xte = torch.tensor(d["X_test"], dtype=torch.float32)
c_train = d["c_train"]
loglib = np.log(d["X_train"].sum(1))
l_mu = torch.tensor([loglib.mean()], dtype=torch.float32)
l_var = torch.tensor([loglib.var()], dtype=torch.float32)  # np.var (population), train set
BATCH = 128


def agg(c, K):  # repo CORTEX-scVI cell-7 agg_clusters_2/3/4
    if K == 7:
        return c
    groups = {2: [[2, 6, 5]], 3: [[2, 6, 5], [1, 3]], 4: [[2, 6, 5], [1, 3], [0]]}[K]
    out = np.full_like(c, len(groups))
    for g, members in enumerate(groups):
        out[np.isin(c, members)] = g
    return out


def run_svi(net, X, n_epochs, optim_args, rng, X_eval=None, freeze_dec_bn=False):
    """Repo helper.train_model: iterep = int(n/128)-1 steps per epoch, minibatches drawn with
    replacement, kl = min(1, epoch/400) on KL_z (epoch = integer step // iterep)."""
    iterep = int(X.shape[0] / float(BATCH)) - 1
    svi = SVI(net.model, net.guide, Adam(optim_args), loss=TraceMeanField_ELBO())
    bn_dec = [m for m in net.dec.modules() if isinstance(m, torch.nn.BatchNorm1d)]
    hist, buf = [], []
    for t in range(iterep * n_epochs):
        epoch = t // iterep
        kl = max(min(1.0, epoch / 400.0), 1e-8)  # Pyro needs scale > 0
        net.train()
        if freeze_dec_bn:
            for m in bn_dec:
                m.momentum = 0.0  # TF test_step ran only the "variational" update ops
        idx = rng.choice(X.shape[0], size=BATCH)
        buf.append(svi.step(X[idx], l_mu, l_var, kl))
        if (t + 1) % iterep == 0:
            row = dict(epoch=epoch, kl=kl, train_loss=float(np.mean(buf)), train_loss_first=buf[0])
            buf = []
            if X_eval is not None:
                net.eval()
                rec, klz, kll = net.elbo_terms(X_eval, l_mu, l_var)
                row.update(test_loss_kl=float((rec + kl * klz + kll).mean()),
                           test_nelbo=float((rec + klz + kll).mean()))
            hist.append(row)
    for m in bn_dec:
        m.momentum = 0.01
    return pd.DataFrame(hist)


def nelbo(net, X, n=10):
    net.eval()
    rec, klz, kll = net.elbo_terms(X, l_mu, l_var, n_samples=n)
    return float((rec + klz + kll).mean()), float(rec.mean()), float(klz.mean()), float(kll.mean())


res = dict(seed=a.seed)
t0 = time.time()
# ---- 1. main training on the train set ------------------------------------
set_seed(a.seed)
pyro.clear_param_store()
net = PyroSCVI(Xtr.shape[1])
rng = np.random.RandomState(a.seed)
hist = run_svi(net, Xtr, a.epochs, {"lr": 4e-4, "eps": 0.01}, rng, X_eval=Xte)
hist.to_csv(pre + "history.csv", index=False)
res["train_time_s"] = time.time() - t0
res["final_train_loss"] = hist.train_loss.iloc[-1]
res["train_nelbo"], *_ = nelbo(net, Xtr)

# ---- 2. latent space: one sampled z of the train cells (repo cell-12) -----
net.eval()
z = net.sample_px(Xtr)["z"].numpy()
zmean = net.sample_px(Xtr)["z_loc"].numpy()
for K in (2, 3, 4, 7):
    lab = agg(c_train, K)
    pred = KMeans(K, n_init=200, random_state=a.seed).fit_predict(z)
    res[f"sil_k{K}"] = silhouette_score(z, lab)
    res[f"nmi_k{K}"] = NMI(lab, pred)
    res[f"ari_k{K}"] = ARI(lab, pred)
pred = KMeans(7, n_init=200, random_state=a.seed).fit_predict(zmean)
res.update(sil_k7_zmean=silhouette_score(zmean, c_train), nmi_k7_zmean=NMI(c_train, pred),
           ari_k7_zmean=ARI(c_train, pred))
if a.seed == 0 and not a.tag:
    np.save(pre + "latent.npy", z)
    xy = TSNE(n_components=2, random_state=0).fit_transform(z)
    pd.DataFrame({"x": xy[:, 0], "y": xy[:, 1], "label": c_train}).to_csv(pre + "tsne.csv", index=False)

# ---- 3. held-out likelihood -------------------------------------------------
res["test_elbo_amort"], res["test_rec_amort"], res["test_klz_amort"], res["test_kll_amort"] = nelbo(net, Xte)
net.eval()
res["test_marg_ll_is"] = float(net.marginal_ll(Xte, l_mu, l_var, n_samples=100).mean())


def tt_args(module_name, param_name):  # optimise only the encoders ("variational" scope)
    return {"lr": 1e-3 if param_name.startswith("enc_") else 0.0, "eps": 0.1}


dec_before = [p.detach().clone() for p in net.dec.parameters()]
tt = run_svi(net, Xte, a.tt_epochs, tt_args, np.random.RandomState(1000 + a.seed), X_eval=Xte,
             freeze_dec_bn=True)
tt.to_csv(pre + "tt_history.csv", index=False)
res["dec_unchanged"] = int(all(torch.equal(p0, p) for p0, p in zip(dec_before, net.dec.parameters())))
res["test_nll"], res["test_rec_tt"], res["test_klz_tt"], res["test_kll_tt"] = nelbo(net, Xte)

# ---- 4. imputation: fresh model on the corrupted train set (repo cell-31) ---
crng = np.random.RandomState(2000 + a.seed)
X0 = d["X_train"].astype(np.float32).copy()
i, j = np.nonzero(X0)
ix = crng.choice(len(i), int(np.floor(0.1 * len(i))), replace=False)
X0[i[ix], j[ix]] = 0.0
res["mask_frac"] = float(np.sum(X0[i[ix], j[ix]] == 0) / X0.size)
set_seed(100 + a.seed)
pyro.clear_param_store()
net2 = PyroSCVI(Xtr.shape[1])
run_svi(net2, torch.tensor(X0), a.imp_epochs, {"lr": 4e-4, "eps": 0.01}, np.random.RandomState(3000 + a.seed))
net2.eval()
orig = d["X_train"][i[ix], j[ix]]
rate = net2.sample_px(torch.tensor(X0))["px_rate"].numpy()
res["imp_l1"] = float(np.median(np.abs(rate[i[ix], j[ix]] - orig)))
rate10 = np.mean([net2.sample_px(torch.tensor(X0))["px_rate"].numpy() for _ in range(10)], axis=0)
res["imp_l1_mean10"] = float(np.median(np.abs(rate10[i[ix], j[ix]] - orig)))
res["total_time_s"] = time.time() - t0
pd.DataFrame([res]).to_csv(pre + "summary.csv", index=False)
for k in ("final_train_loss", "test_elbo_amort", "test_nll", "test_marg_ll_is", "sil_k7", "nmi_k7",
          "ari_k7", "imp_l1", "mask_frac", "dec_unchanged", "total_time_s"):
    print(f"{k}: {res[k]:.6g}")
