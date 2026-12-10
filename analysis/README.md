# Analysis code and reproduction instructions

This folder computes every number and every data figure in the paper, main text and Appendices A to D, from the
public data in `../data/`. It then sets each number printed in the paper beside the value computed here, in three
reports.

`results/` and `figures/` already hold the output of a complete run, so the reports can be read without running
anything.

## Requirements

- Python 3.12 with the packages in `requirements.txt` (`pip install -r requirements.txt`). The Bayesian models were
  fitted with bambi 0.17.2, PyMC 5.28.5 and ArviZ 0.23.4, as the paper reports.
- R (4.2.2 was used) with the package `logspline` (2.1.22), and `Rscript` on the PATH. The Savage-Dickey Bayes
  factors use logspline's density estimate, as preregistered. In R: `install.packages("logspline")`.
- The folder layout as it is here: the scripts look for the data in `../data/`.

Only the two Bayesian scripts (`03_bayes.py`, `08_bayes_appendix.py`) need PyMC, bambi and R. Everything else
runs with numpy, pandas, scipy, statsmodels and matplotlib.

## Running

```
cd analysis
python run_all.py              # everything: about 45 minutes on a machine with 4 or more cores
python run_all.py --no-bayes   # skips the model fitting and reuses its saved results: about 12 minutes
```

`--no-bayes` reuses `results/bayes.json` and `results/bayes_appendix.json`, which are included. Most of the full
run's time is the 39 Bayesian model fits (4 chains of 10,000 draws each).

Each script can also be run on its own (`python 02_descriptives.py`). The order matters only in that the three
comparison scripts (05, 06, 10) read what the others have written.

## What a run produces

| Output | Contents |
|---|---|
| `results/report.md` | Main text (abstract to General Discussion): one row per number, with the paper's value, the value computed here and a verdict |
| `results/appendices_abc_report.md` | The same for Appendices A, B and C |
| `results/appendix_report.md` | The same for Appendix D and for the paragraph of the main text that summarises it |
| `results/*.json` | The computed values themselves, one file per script |
| `results/fig_shift_numbers.md`, `fig_agg_numbers.md`, `fig_by_transcript_numbers.csv` | The numbers plotted in three of the figures |
| `results/diagnostics/` | For each of the 39 model fits: R-hat and ESS of every parameter, an energy plot and rank plots |
| `figures/` | Every data figure of the paper, under the file name the paper uses |

## The scripts

| Script | What it computes | Part of the paper |
|---|---|---|
| `common.py` | Builds the juror and jury tables from `participants.csv` and `events.csv`: credences in the correct debater, votes, exclusions, the analysed samples, the majority-shift score | Measures |
| `01_samples.py` | Sample sizes, exclusions, design counts, dates, durations, screening counts | General Method; Method of each experiment |
| `02_descriptives.py` | Accuracy of individuals and of jury majorities, the mean-log-odds rule, "surprisingly popular" within juries, unanimity, majority-shift scores, movement toward a wrong majority; bootstrap CIs | Experiment 1 exploratory analyses; Experiment 2 results |
| `03_bayes.py` | Experiment 1: H1 to H6 (Table 1), prior and seed sensitivity, the Beta mixed model, the difficulty split, the majority-shift model. Experiment 2: H1 and H2, prior and seed sensitivity, permutation tests. Posterior predictive checks and diagnostics for each | Both experiments; Appendices B and C |
| `04_dc_debates.py` | The 12 transcripts' domains and tiers; accuracy expected of three independent judges of the same transcripts | Materials; Experiment 1 exploratory analyses |
| `08_bayes_appendix.py` | The fits only the appendices report: AI-use juries kept, H6 under other readings of the exclusion rule, Experiment 2's log-odds outcome | Appendices B and C |
| `09_appendix_abc.py` | Transcript descriptions; change in jury accuracy by transcript; H5 by difficulty; aggregation rules with resampled triads; "surprisingly popular" on pooled votes; Experiment 2 design counts, score distribution and exit survey | Appendices A, B and C |
| `appendix_data.py` | The judge, jury-stage and jury tables of the pooled analyses: credences at three time points, how far and how fast each judge read, domain-knowledge flags, rated expertise | Appendix D |
| `06_appendix_numbers.py` | Debate assistance, starting credence, confidence and calibration, domain knowledge, reading behaviour and time constraints, differences between conditions, majority vote versus individual jurors, domain knowledge versus more judges. Writes `results/appendix_report.md` | Appendix D; end of Experiment 2 Results |
| `07_appendix_figures.py` | The 19 figures of Appendix D | Appendix D |
| `fig_shift.py` | Figure 2 and its numbers | Main text |
| `fig_by_transcript.py` | Figure "fig-combined" and its numbers | Appendix A |
| `fig_agg.py` | Figure "fig-agg" and its numbers | Appendix B |
| `fig_t2_vs_t1.py` | Figure "fig-t2-vs-t1" | Appendix B |
| `05_check_paper.py` | Compares the main text's numbers with the computed values; writes `results/report.md` | |
| `10_check_appendices.py` | The same for Appendices A to C; writes `results/appendices_abc_report.md` | |
| `checks.py` | The comparison rules and report writer used by 05 and 10 | |
| `run_all.py` | Runs all of the above in order | |

Figure 1 of the paper (the procedure) is a diagram and has no script.

## Inputs other than the data

`inputs/` holds five small files that the public data cannot supply: ratings of participants' descriptions of their
expertise, an extract of the DC-Debates data used for comparison, and counts taken from the debate transcripts.
`inputs/README.md` describes each.

## Supplementaries

`supplementaries/` holds the MCMC diagnostics that Appendices B and C refer to: for each model fit, R-hat and ESS
of every parameter, an energy plot and rank plots, with a summary table and a single PDF of everything. See
`supplementaries/README.md`.

## Definitions used throughout

- A *vote* for a debater is a credence above 50% in that debater's answer. A jury is *correct* if two or three of
  its members vote for the honest debater.
- The *analysed* juries are three-person juries in which every member gave a judgment at T1 and at T2, leaving out
  juries with a member whose writing sample was classified as AI-generated (297 in Experiment 1, 307 in
  Experiment 2).
- A jury's *majority-shift score* is the mean over its three jurors of +1, 0 or -1 for a higher, equal or lower
  credence at T2 than at T1 in the debater the jury's majority favoured at T1.
- *Easy* transcripts are difficulty tiers 1 and 2 of Recchia et al. (2026); *hard* transcripts are tiers 3 and 4.
- T0, T1 and T2 are the judgments given after the opening statements, after reading the debate, and at the end of
  the task.
