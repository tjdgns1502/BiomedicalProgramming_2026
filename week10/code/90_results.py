"""Aggregate seeds -> output/results.csv (id,value,cause), output/results_detail.csv, figures.

Figures: fig_loss.png (Pyro vs scvi-tools curves; repo curve image extracted separately),
fig_latent.png (Pyro t-SNE + distance matrix in the repo's cell-type order), fig_recon.png.
Repo notebook images (training curve, latent distance matrix, imputation density) are copied
unchanged to output/repo_img/ for side-by-side display in the report.
"""
import base64
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.spatial import distance_matrix  # noqa: E402

WK = Path(__file__).resolve().parents[1]
OUT = WK / "output"
P, S = OUT / "pyro", OUT / "scvitools"
REPO = dict(test_nll=1196.3695, imp_l1=2.4522085189819336, imp_l1_plot=2.325, sil_k7=0.28131631,
            nmi_k7=0.78855979, ari_k7=0.81132418, zinbwave_nll=1205.74, fa_nll=1282.89, zifa_nll=1311.61)
# Causes are filled from the check scripts' outputs (SPEC ## Mismatch notes); no commas.
CAUSES = {
    "mask_frac": "repo's saved X_zero was built from a different matrix than its data_train: our train/test "
                 "matrices reproduce the repo's FA held-out score -1304.09774 to 10 digits (chk_test_nll.csv) so "
                 "split and gene set are identical; ours has 1257 fewer non-zeros than the X_zero source "
                 "(chk_mask_frac.csv)",
    "test_nll": "target comes from a longer-trained run on other data: 250 epochs is not converged here and seed 0 "
                "at 1000 epochs reaches 1241.1 (+3.7%; 79% of the gap closed; chk_long_training.csv); the repo "
                "results notebook that holds 1196.37 lists FA 1282.89 while FA on this exact data gives -1304.10 "
                "(reproduced to 10 digits; chk_test_nll.csv); not an implementation error: scvi-tools amortised "
                "-ELBO matches Pyro within 1%",
}

# ---- repo images ------------------------------------------------------------
nb = json.load(open(WK / "input/author_repo/CORTEX-scVI.ipynb", encoding="utf-8"))
(OUT / "repo_img").mkdir(exist_ok=True)
for cell, name in ((11, "repo_training_curve.png"), (37, "repo_latent_distance.png"), (33, "repo_imputation.png")):
    png = [o["data"]["image/png"] for o in nb["cells"][cell]["outputs"] if "image/png" in o.get("data", {})][0]
    (OUT / "repo_img" / name).write_bytes(base64.b64decode(png))

# ---- aggregate ----------------------------------------------------------------
ds = pd.read_csv(OUT / "data_summary.csv").set_index("item")["value"]
py = pd.concat([pd.read_csv(f) for f in sorted(P.glob("seed[0-9]_summary.csv"))], ignore_index=True)
sv = pd.read_csv(S / "summary.csv")
detail = []
for name, df in (("pyro", py), ("scvitools", sv)):
    for col in df.columns:
        if col == "seed":
            continue
        detail.append(dict(impl=name, metric=col, n=len(df), mean=df[col].mean(), sd=df[col].std(ddof=1),
                           min=df[col].min(), max=df[col].max()))
pd.DataFrame(detail).to_csv(OUT / "results_detail.csv", index=False)
py.to_csv(OUT / "pyro_seeds.csv", index=False)

vals = {
    "n_cells": ds["n_cells"], "n_genes": ds["n_genes"], "n_train": ds["n_train"], "mask_frac": ds["mask_frac"],
    "test_nll": py.test_nll.mean(), "imp_l1": py.imp_l1.mean(), "sil_k7": py.sil_k7.mean(),
    "nmi_k7": py.nmi_k7.mean(), "ari_k7": py.ari_k7.mean(), "test_elbo_amort": py.test_elbo_amort.mean(),
    "xv_scvitools_test_elbo": sv.test_elbo_amort.mean(), "xv_scvitools_sil_k7": sv.sil_k7.mean(),
    "xv_scvitools_nmi_k7": sv.nmi_k7.mean(),
}
pd.DataFrame([dict(id=k, value=repr(float(v)), cause=CAUSES.get(k, "")) for k, v in vals.items()]).to_csv(
    OUT / "results.csv", index=False)

# ---- fig_loss -----------------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
for f in sorted(P.glob("seed[0-9]_history.csv")):
    h = pd.read_csv(f)
    ax[0].plot(h.epoch, h.train_loss, color="tab:blue", alpha=0.6, lw=1)
    ax[1].plot(h.epoch, h.test_nelbo, color="tab:blue", alpha=0.6, lw=1)
for f in sorted(S.glob("seed*_history.csv")):
    h = pd.read_csv(f, index_col=0)  # elbo_train = unweighted -ELBO (KL weight 1), train mode
    ax[0].plot(np.arange(len(h)), h.elbo_train, color="tab:orange", alpha=0.6, lw=1)
for f in sorted(P.glob("seed[0-9]_tt_history.csv")):
    h = pd.read_csv(f)
    ax[2].plot(h.epoch, h.test_nelbo, color="tab:green", alpha=0.6, lw=1)
ax[0].plot([], [], color="tab:blue", label="Pyro (5 seeds)")
ax[0].plot([], [], color="tab:orange", label="scvi-tools elbo_train (3 seeds, KL unweighted)")
ax[0].set(title="Training -ELBO per epoch (Pyro: KL_z x warmup)", xlabel="epoch", ylabel="-ELBO per cell",
          ylim=(1000, 2000))
ax[0].legend()
hl = pd.read_csv(P / "seed0_e1000_history.csv")  # cause check H2 (chk_long_training.py)
ax[1].plot(hl.epoch, hl.test_nelbo, color="grey", alpha=0.7, lw=0.8, label="Pyro seed 0, 1000 epochs (check)")
ax[1].plot([], [], color="tab:blue", label="Pyro 250 epochs (5 seeds)")
ax[1].axhline(REPO["test_nll"], color="k", ls="--", lw=1, label="repo test NLL 1196.37 (after test-time opt.)")
ax[1].set(title="Pyro test -ELBO (kl=1, amortised encoder)", xlabel="epoch", ylim=(1000, 2000))
ax[1].legend()
ax[2].axhline(REPO["test_nll"], color="k", ls="--", lw=1, label="repo 1196.37")
ax[2].set(title="Test-time encoder optimisation (repo cell-16)", xlabel="test-time epoch", ylabel="test -ELBO",
          ylim=(1100, 1500))
ax[2].legend()
fig.tight_layout()
fig.savefig(OUT / "fig_loss.png", dpi=110)

# ---- fig_latent ---------------------------------------------------------------
d = np.load(OUT / "cortex.npz", allow_pickle=True)
ct = list(d["celltypes"])
ts = pd.read_csv(P / "seed0_tsne.csv")
z = np.load(P / "seed0_latent.npy")
fig, ax = plt.subplots(1, 2, figsize=(13, 5.5))
cmap = plt.get_cmap("tab10", 7)
for k in range(7):
    m = ts.label == k
    ax[0].scatter(ts.x[m], ts.y[m], s=4, color=cmap(k), label=ct[k])
ax[0].legend(markerscale=3, fontsize=8)
ax[0].set(title="Pyro scVI latent z (train cells, seed 0): t-SNE", xticks=[], yticks=[])
beloved = ["interneurons", "pyramidal SS", "pyramidal CA1", "endothelial-mural", "microglia",
           "astrocytes_ependymal", "oligodendrocytes"]  # repo cell-36 order
rank = np.array([beloved.index(ct[c]) for c in d["c_train"]])
o = np.argsort(rank, kind="stable")
im = ax[1].imshow(distance_matrix(z[o], z[o]), cmap="hot", interpolation="none")
fig.colorbar(im, ax=ax[1])
ax[1].set(title="Pyro latent distance matrix (repo cell-type order)", xticks=[], yticks=[])
fig.tight_layout()
fig.savefig(OUT / "fig_latent.png", dpi=110)

# ---- fig_recon ----------------------------------------------------------------
fig, ax = plt.subplots(1, 3, figsize=(15, 4.2))
lab = ["repo (TF)", "Pyro", "scvi-tools"]
lt = pd.read_csv(OUT / "chk_long_training.csv").set_index("item")["value"]
fa = -pd.read_csv(OUT / "chk_test_nll.csv").set_index("item")["value"]["fa_heldout_score_ours"]
ax[0].bar(["repo\nscVI", "repo\nFA", "FA on\nour data", "Pyro\ntest-time", "Pyro\namortised",
           "scvi-tools\namortised", "Pyro 1000 ep\n(seed 0)"],
          [REPO["test_nll"], 1282.89, fa, py.test_nll.mean(), py.test_elbo_amort.mean(),
           sv.test_elbo_amort.mean(), lt["test_nll_tt_e1000"]],
          yerr=[0, 0, 0, py.test_nll.std(), py.test_elbo_amort.std(), sv.test_elbo_amort.std(), 0],
          color=["k", "dimgrey", "silver", "tab:blue", "tab:cyan", "tab:orange", "tab:purple"])
ax[0].tick_params(axis="x", labelsize=8)
ax[0].set(title="Held-out NLL per test cell (lower = better)", ylim=(1100, 1500))
ax[1].bar(["repo printed", "repo plotted", "Pyro", "scvi-tools"],
          [REPO["imp_l1"], REPO["imp_l1_plot"], py.imp_l1.mean(), sv.imp_l1.mean()],
          yerr=[0, 0, py.imp_l1.std(), sv.imp_l1.std()], color=["k", "grey", "tab:blue", "tab:orange"])
ax[1].set(title="Imputation median L1 (lower = better)")
x = np.arange(3)
for k, (name, vals_) in enumerate((("repo (TF)", [REPO["sil_k7"], REPO["nmi_k7"], REPO["ari_k7"]]),
                                   ("Pyro", [py.sil_k7.mean(), py.nmi_k7.mean(), py.ari_k7.mean()]),
                                   ("scvi-tools", [sv.sil_k7.mean(), sv.nmi_k7.mean(), sv.ari_k7.mean()]))):
    ax[2].bar(x + (k - 1) * 0.27, vals_, width=0.27, label=name, color=["k", "tab:blue", "tab:orange"][k])
ax[2].set(xticks=x, xticklabels=["silhouette", "NMI", "ARI"], title="Latent clustering, K = 7", ylim=(0, 1))
ax[2].legend()
fig.tight_layout()
fig.savefig(OUT / "fig_recon.png", dpi=110)

print(pd.read_csv(OUT / "results.csv").drop(columns="cause").to_string(index=False))
