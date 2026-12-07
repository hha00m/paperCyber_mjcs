# Temporal Graph Networks for Lateral-Movement Detection — Reproduction Package (revision)

This package reproduces every table, figure and quoted number in the revised manuscript, its
Supplementary Material and the response to the editor. All data are synthetic, produced by the
simulator in `src/simulate.py`. The code runs single-threaded on a CPU with NumPy, SciPy,
scikit-learn and Matplotlib. The model and its autograd engine are implemented from scratch.

## What changed since the submitted version

1. **Simulator timestamp bug (fixed).** In the submitted `simulate.py`, regular-user logon times
   were clipped to `[base, base+DAY]` *before* `base` was added. Every regular-user event of day d
   therefore landed at `t = 2·d·DAY`. The fix clips to `[0, DAY)`. Setting
   `SimConfig(legacy_time_bug=True)` (scenario `legacy`) reproduces the submitted corpus
   bit-for-bit.
2. **Alert accounting (fixed).** Alerts/day used a denominator of `day.max() − 14 + 1`, which is 41
   on the buggy corpus, instead of the 14 test days. The 0.1%-FPR threshold also used `score ≥
   quantile`, so EdgeBank's tied binary scores flagged every novel pair, at a ≈10% FPR. Metrics are
   now computed by `src/analyze.py`, which applies an explicit randomized tie rule, a conservative
   rule, EdgeBank's native operating point and a deployable threshold.
3. **Identity ablation** is now retrained from scratch (`no_id`). The submitted test-time zeroing is
   kept as `knockout_noid`.
4. **New variants:** `light` (ID+R: identity + recency-weighted mean, no attention, no GRU) and
   `id_only` (identity only, no neighbours, no GRU).
5. **Scope scenarios:** host population, onboarding, traffic pattern and attack behaviour (see
   `SCENARIOS` in `src/run_job.py`).

## Layout

    src/simulate.py          simulator (+ scenario knobs, campaign ids, legacy switch)
    src/prep.py              host->host temporal graph
    src/autograd.py, tgn.py, train.py   model, variants, causal training/scoring
    src/baselines.py         EdgeBank, Isolation Forest, supervised logistic regression
    src/run_job.py           one (scenario, seed, method) job -> per-edge scores + cost JSON
    src/jobqueue.py          resumable 2-worker queue over all jobs
    src/analyze.py           all metrics from stored scores (thresholds, ties, campaigns, alerts)
    src/paper_numbers_rev.py every quoted number -> results/numbers_rev.json, tables_rev.json
    src/verify_numbers.py    independent re-derivation of headline numbers (separate code path)
    src/fig_rev.py, fig_arch.py, render.sh, render_rev.sh   figures and equations
    src/build_revised.py, build_supplement.py, build_response.py, build_titlepage.py   documents
    src/lanl_loader.py       loader for the real LANL 2015 corpus (not redistributed)
    results/rev/<scenario>/s<seed>/   graph.npz, <method>.npz (score of every edge), <method>.json (cost)
    submitted_version/       scripts and results.json of the submitted version, for reference only

## Reproduce

    pip install numpy scipy scikit-learn matplotlib pillow python-docx
    python src/paper_numbers_rev.py   # metrics + numbers from stored scores (minutes)
    python src/verify_numbers.py      # independent check; exits non-zero on any mismatch
    python src/fig_rev.py             # figures
    python src/build_revised.py; python src/build_supplement.py   # documents

To rerun the experiments from scratch (about 13 CPU-hours single-threaded), first move
`results/rev` aside, then start two workers:

    python src/jobqueue.py 1 & python src/jobqueue.py 2 &

A single job runs as `python src/run_job.py <scenario> <seed> <method>`, for example
`python src/run_job.py legacy 0 full`. That job regenerates the submitted seed-0 TGN scores exactly.

## Real data

To run the same protocol on the LANL 2015 corpus, obtain `auth.txt.gz` and `redteam.txt.gz` from
https://csr.lanl.gov/data/cyber1/ (registration required) and use `src/lanl_loader.py`.

## Package parts

Because of upload limits, the package is split into three zip files. Unzip all three into the same
folder; they merge into one `Reproduction_Package/` tree.

- Part 1: code, figures, derived results (`results/*.json`) and the per-edge scores for the scenarios
  `base`, `legacy`, `hosts_small` and `attack_stealthy`.
- Part 2: scores for `hosts_large`, `onboard_none` and `onboard_high`.
- Part 3: scores for `traffic_drift`, `traffic_bursty`, `attack_mimicry`, `attack_smash` and `attack_spray`.

Part 1 alone is enough to check the base-enterprise results and the reconciliation with the submitted
version. The scope tables need all three parts.
