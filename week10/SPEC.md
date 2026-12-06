# SPEC week10 — scVI (Lopez 2018) in Pyro on CORTEX

Source of truth after Triage. Later steps read this file, not the paper.
scripts/verify.sh parses the three sections below; keep their headings and formats.
"repo" = input/author_repo (authors' TF scVI reproducibility code; Python 2.7 + TF 1.3, not runnable here).

## Context
- Paper: Lopez, Regier, Cole, Jordan, Yosef. Deep generative modeling for single-cell transcriptomics. Nat Methods 2018;15:1053  | input: input/Deep Generative Modeling for Single-cell Transcriptomics.pdf
- Data: CORTEX (Zeisel 2015 mouse cortex), expression_mRNA_17-Aug-2014.txt placed by the user at data/raw/expression.bin (121 MB; 19,972 genes x 3,005 cells, 7 level1class labels)  | public code: yes, input/author_repo (README: TF 1.3, Python 2.7)
- Language: Pyro (notice: model + guide, distribution declarations, SVI)  | cross-validation: scvi-tools 1.5.2 (current official PyTorch scVI)
- Analyses (n=3): (1) training loss curve and convergence; (2) latent space: t-SNE + clustering scores (silhouette, NMI, ARI, K=7); (3) reconstruction: held-out -ELBO (test NLL) and imputation median L1

## Analysis choices (copied from Methods; cite page)
- Cohort: all 3,005 cells; genes = top 558 by std of raw counts over all cells (p.12 "top 558 genes ordered by variance"; repo CORTEX-prepro cell-8 np.std argsort()[-558:])
- Split: sklearn train_test_split(random_state=0), test_size 0.25 -> 2,253 train / 752 test (repo CORTEX-prepro cell-9; shape (2253,558) printed in CORTEX-scVI cell-6). Labels = level1class coded 0..6 alphabetically (repo celltypes array)
- Model (p.8-9): z ~ N(0,I_10); log l ~ N(mean, var of log library size of the TRAIN set, np.var); rho = softmax(f_w(z)); x ~ ZINB(l*rho, theta_g gene-wise, gate logits f_h(z)); mean-field Gaussian guide q(z|x) q(log l|x) on log(1+x)
- Networks (repo scVI.py:234-447): 1 hidden layer x 128, ReLU, BatchNorm; dropout 0.1 on the layer INPUT, encoders only; separate z and l encoders; var = exp(linear); weights truncated normal sd 0.01; theta = exp(px_r), px_r ~ N(0,1) init (repo random_normal)
- Loss (repo scVI.py:484): mean over minibatch of recon + kl_scale*KL_z + KL_l, analytic KLs (p.9)
- Training (p.10 Adam eps 0.01, M = 128; repo CORTEX-scVI cell-3/10, helper.py:28-51): Adam lr 4e-4 eps 0.01; 250 epochs x 16 steps (iterep = int(2253/128)-1); minibatch of 128 drawn with replacement; KL warmup kl = min(1, floor(step/16)/400) on KL_z only
- Test NLL (repo CORTEX-scVI cell-16 + scVI.py:500-506 "test time optimizer to compare log-likelihood score of ZINB-WaVE", helper.py:220-225): after training, optimize ONLY the encoder ("variational") parameters on the test set for 1000 epochs x 4 steps (iterep = int(752/128)-1), Adam lr 1e-3 eps 0.1, same warmup, train mode; then -ELBO at kl=1, eval mode, mean over the 752 test cells. Decoder BN running stats frozen during this phase (TF update ops limited to "variational")
- Clustering (repo cell-12, benchmarking.py:35-37): latent = one SAMPLED z (eval mode) for the 2,253 train cells; KMeans(K=7, n_init=200); silhouette(latent, true labels), NMI and ARI (true vs KMeans). Paper p.14: T = 200 initialisations
- Imputation (repo cell-31, benchmarking.py:41-76, helper.py:208-218): corrupt the TRAIN matrix: choose floor(0.1 * nnz) non-zero entries without replacement and set them to 0; train a FRESH model 200 epochs on it (library prior still from the uncorrupted train set); imputed = px_rate = l * rho from one sampled (z, l) in eval mode; score = median |imputed - original| over the chosen entries
- Not stated in paper or repo (our assumption): cell order = file column order; 5 seeds (0-4) and the primary value = mean over seeds (repo shows one run); evaluation -ELBO averaged over 10 reparametrised draws (same expectation as the repo's single draw); KL_z warmup weight floored at 1e-8 at epoch 0 because Pyro rejects scale 0 (KL_z contribution < 1e-6 nats); TF BatchNorm defaults kept (momentum 0.99, eps 1e-3)
- Paper vs repo conflicts (repo followed): paper p.14 "multiply with Ber(0.9)" vs repo benchmarking.py:55 np.random.binomial(1, 0.1) with no size -> one scalar for all chosen entries; repo's saved X_zero has 7.09% of entries masked (cell-25), i.e. the draw was 0 and all chosen entries were zeroed. Paper p.9 "all networks use dropout" vs repo decoder without dropout. Paper p.10 gives no learning rate; repo uses 4e-4

## Requirements
- [x] Pyro scVI: model and guide with explicit distribution declarations (pyro.sample sites), trained by SVI (code/scvi_pyro.py, code/02_train.py)
- [x] Same preprocessing and training conditions as the reference implementation (output/data_summary.csv: n cells, genes, split, mask fraction)
- [x] Figure: training loss curves and convergence, Pyro vs reference implementation (output/fig_loss.png)
- [x] Figure: latent space visualisation, t-SNE of z coloured by the 7 cell types, Pyro vs reference implementation (output/fig_latent.png)
- [x] Figure: reconstruction performance comparison (test NLL, imputation L1) Pyro vs repo vs scvi-tools (output/fig_recon.png)
- [x] Loss/convergence, latent representation and reconstruction compared with the reference implementation (output/results.csv, report.html)
- [x] Causes of differences analysed (## Mismatch notes, report.html)
- [x] AI code modification history analysed (ERRORS.md rows + report.html section)
- [x] Cross-validation of >=1 key number in a second language/package
- [x] Korean HTML report (report.html): process diagram, paper vs ours vs teammates, prompt/orchestration vs results, glossary
- [x] AI errors this week logged in ERRORS.md (or "none found" stated)

## Required outputs
- SPEC.md
- PLAN.md
- output/results.csv
- output/data_summary.csv
- output/fig_loss.png
- output/fig_latent.png
- output/fig_recon.png
- report.html
- RETRO.md

## Targets
Types: abs |ours-paper|<=tol, rel |ours-paper|<=tol*|paper|, lt ours<paper.
Tolerances fixed before any training run. "paper" = repo's saved value (paper's Supp. Tables are not in input/).
test_nll rel 0.02: about twice the smallest between-method gap in the repo's comparison (scVI 1196.37 vs ZINB-WaVE 1205.74, 0.8%).
imp_l1 rel 0.10: the repo's two saved scVI values (2.452 printed, 2.325 plotted) differ by 5%. Clustering: KMeans without seed in the repo;
NMI/ARI of the same model differ across the repo's notebooks; abs 0.05 (silhouette, NMI), 0.10 (ARI).
Counts and the mask fraction are deterministic given the preprocessing: abs 0 / 1e-6.

| id | source | paper | tol | type |
|----|--------|-------|-----|------|
| n_cells | p.12; repo prepro cell-4 | 3005 | 0 | abs |
| n_genes | p.12; repo scVI cell-9 | 558 | 0 | abs |
| n_train | repo scVI cell-6 | 2253 | 0 | abs |
| mask_frac | repo scVI cell-25 | 0.07087085797192752 | 0.000001 | abs |
| test_nll | repo results/log-likelihood.ipynb:192 (scVI, CORTEX) | 1196.3695 | 0.02 | rel |
| imp_l1 | repo scVI cell-31 | 2.4522085189819336 | 0.10 | rel |
| sil_k7 | repo scVI cell-12 | 0.28131631 | 0.05 | abs |
| nmi_k7 | repo scVI cell-12 | 0.78855979 | 0.05 | abs |
| ari_k7 | repo scVI cell-12 | 0.81132418 | 0.10 | abs |
| xv_scvitools_test_elbo | xv:test_elbo_amort | - | 0.02 | rel |
| xv_scvitools_sil_k7 | xv:sil_k7 | - | 0.05 | abs |
| xv_scvitools_nmi_k7 | xv:nmi_k7 | - | 0.05 | abs |

test_elbo_amort (results.csv only, no paper value) = Pyro test -ELBO at kl=1 WITHOUT test-time optimisation, comparable with scvi-tools get_elbo.

## Mismatch notes
- mask_frac (ours 0.070771 vs 0.070871): H1 gene swap at the near-tied std boundary and H2 different split were both possible (chk_mask_frac.py: rank 558/559 std gap 0.07%, boundary swaps move nnz up to 1184; split nnz SD 2087) but both are ruled out by chk_test_nll.py: FA held-out score on our split = repo CORTEX-prepro cell-16 value -1304.09774 to 10 digits, so train/test matrices are identical. Cause: the repo's saved X_zero/i/j/ix files were made from a different matrix than its data_train.
- test_nll (ours 1418.3 vs 1196.37, +18.5%): H1 (chk_test_nll.py) data identical (FA above), but the repo results notebook holding 1196.37 lists FA 1282.89 (not 1304.10) and ZINB-WaVE 1205.74 (prepro cell-17 printed 1228.40) -> target produced by another run/data version; CORTEX-scVI cell-16 (the procedure) was interrupted, no saved value. H2 (chk_long_training.py) undertraining: seed 0 at 1000 epochs -> test-time NLL 1241.1 (+3.7%), 79% of the gap closed; same model's K=7 NMI/ARI fall (0.761->0.693, 0.778->0.640). Implementation error ruled out: scvi-tools amortised test -ELBO equals Pyro's within 1% (xv row); architecture and loss checked line by line against scVI.py:16-53, 89-98, 369-447, 477-484. Primary value kept at the SPEC protocol (250 epochs).
