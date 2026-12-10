# Supplementary material: MCMC diagnostics

Appendices B and C of the paper say that R-hat and ESS values, energy plots and rank plots for the Bayesian model
fits are available on OSF. They are here.

| File or folder | Contents |
|---|---|
| `diagnostics.pdf` | Everything in one document: summary tables, then one section per fit with its R-hat and ESS table, energy plot and rank plots |
| `diagnostics_summary.csv` | One row per fit: sampler settings, maximum R-hat, minimum bulk and tail ESS, divergences, E-BFMI of each chain |
| `experiment_1/` | The 13 fits of Appendix B (Experiment 1): three files per fit |
| `experiment_2/` | The 9 fits of Appendix C (Experiment 2): three files per fit |
| `further_fits/` | Five further fits the paper reports (see below): three files per fit |
| `original_runs.json` | The summary of the `experiment_1/` and `experiment_2/` fits in machine-readable form; `../10_check_appendices.py` reads it |

Each fit has three files, named after the fit:

- `<fit>_parameters.csv`: rank-normalised R-hat, bulk ESS and tail ESS of every element of every model parameter and
  of each contrast (`H1`, `H2`, `H3`). `parameter` is the model term, `element` the level within it (a transcript
  number, or a jury identifier for the jury-level effects of the mixed models).
- `<fit>_energy.png`: the energy plot (marginal energy and energy transition distributions).
- `<fit>_rank.png`: rank plots of the contrasts, by chain.

## Which runs these are

`experiment_1/` and `experiment_2/` hold the diagnostics of the runs whose results the paper reports. The numbers the
appendices quote come from them:

| | Fits | Max. R-hat | Min. bulk ESS | Min. tail ESS | Min. per-chain E-BFMI |
|---|---:|---:|---:|---:|---:|
| Experiment 1, all fits (Appendix B) | 13 | 1.001 | 6,539 | 8,348 | 0.56 |
| Experiment 2, main fit (Appendix C) | 1 | 1.0004 | 36,372 | 26,274 | 1.00 |
| Experiment 2, the eight further fits (Appendix C) | 8 | 1.0006 | 17,922 | 23,101 | 0.97 |

No accepted fit had a divergent transition. Experiment 1's H6 model had 4 divergent transitions at the default
sampler settings and was accepted after the first preregistered remedy (target_accept 0.95, 4,000 warmup draws); its
files are those of the accepted fit.

`further_fits/` covers five fits the paper reports for which no diagnostic files were saved at the time: the
majority-shift model applied to Experiment 1's juries (all juries, and juries whose initial majority was wrong; main
text, Exploratory Analyses) and the H6 model under three other readings of the exclusion rule (Appendix B, "Exclusion
rule ambiguities"). Their diagnostics come from the run of the analysis code in this repository, which refits every
model in the paper. All five met the acceptance criteria.

## Reproducing diagnostics

MCMC diagnostics belong to one particular run: refitting a model gives slightly different effective sample sizes even
with the same seed, because the result depends on the order of the rows of the data and on the machine. Running
`../03_bayes.py` and `../08_bayes_appendix.py` refits every model and writes the same three files per fit to
`../results/diagnostics/`. `../results/appendices_abc_report.md` compares that run with the values the paper quotes.

## Software and settings

bambi 0.17.2, PyMC 5.28.5 (NUTS), ArviZ 0.23.4. Four chains of 10,000 post-warmup draws; 2,000 warmup draws and
target_accept = 0.9 unless stated otherwise in `diagnostics_summary.csv`. Acceptance criteria (preregistered):
rank-normalised R-hat at most 1.01 for every parameter and contrast, no post-warmup divergences, and E-BFMI above 0.3
in every chain.
