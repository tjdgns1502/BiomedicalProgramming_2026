# PLAN week10

Structure: C (A + doc-explorer). Reason: the repo notebooks that hold the reference settings and numbers are > 30 pages (CORTEX-scVI.ipynb 0.8 MB, CORTEX-prepro.ipynb 1.2 MB); doc-explorer returned settings + saved numbers, then targeted reads of helper.py/scVI.py/benchmarking.py confirmed the test-time optimisation, warmup and corruption code. No B evidence (no exclusions, weights or imputation of covariates); no D (one model, minutes of CPU).

1. code/01_data.py: parse expression.bin, top-558 genes by std, level1class codes, train_test_split(random_state=0); write output/cortex.npz, output/data_summary.csv (n, mask fraction).
2. code/scvi_pyro.py: Pyro model/guide (pyro.sample z, log_l, x ~ ZINB), SVI with TraceMeanField_ELBO (analytic KL), Adam lr 4e-4 eps 0.01, 1/B scaling = repo's minibatch mean.
3. code/02_train.py --seed s (s = 0..4, parallel processes): train 250 epochs (loss history), clustering K=2,3,4,7 on sampled z of train cells, t-SNE coords (seed 0), amortised test -ELBO, test-time encoder optimisation 1000 epochs -> test_nll, importance-sampled log p(x) (extra), fresh model on corrupted train 200 epochs -> imp_l1. Writes output/pyro/seed{s}_*.csv.
4. code/xv_scvitools.py: scvi-tools SCVI with matched settings, same split; loss history, amortised test -ELBO, clustering, imputation.
5. code/90_results.py: means over seeds -> output/results.csv (id,value,cause), figures fig_loss/fig_latent/fig_recon.
6. verify.sh; mismatch causes (<= 2 check scripts per FAIL target); SPEC Mismatch notes.
7. code/95_report.py -> report.html; RETRO.md; usage end; commit.
