This repository contains data and analysis code accompanying the paper "Structured Deliberation Does Not Improve Human Judgement Accuracy on AI Debates" and its appendices investigating the relationships between judge accuracy and debate assistance, annotator expertise, and time constraints.

## The studies

In two online experiments, people judged a structured debate between an honest and a dishonest debater as members
of three-person juries. Juries were assigned to one of three conditions: a control condition, an exposure condition
in which jurors saw each other's written reasoning, and a discussion condition in which they also saw each other's
comments. Experiment 1 (297 analysed juries) tested whether exposure or discussion improved judgments. Experiment 2
(307 analysed juries) was a preregistered replication of an exploratory finding of Experiment 1: that jurors moved
toward their jury's initial majority.

The appendices pool both experiments (2,030 judges) to examine how judge accuracy relates to:

- **debate assistance**: accuracy before and after reading the debate
- **expertise**: domain knowledge in the broad topic of the question the debates were on (e.g. physics, computer programming)
- **time constraints**: how far judges read in the time allowed
- **cost**: given that one would normally expect to pay different amounts for judges with and without specialised domain knowledge, whether a larger jury of judges without domain knowledge can stand in for a smaller one of judges with domain knowledge

## Contents

```
README.md
data/                          participant-level data from both experiments
  README.md                    overview of the data
  DOCUMENTATION.md             how the data were collected and processed; every variable defined
  experiment_1/                participants.csv, juries.csv, comments.csv, events.csv
  experiment_2/                the same four files
analysis/                      code that computes every number and data figure in the paper from data/
  README.md                    how to run it, and what to expect
  run_all.py                   runs everything
  01_... to 10_..., fig_*.py   the analysis scripts
  inputs/                      five small input files that are not part of the data (described in analysis/README.md)
  results/                     the output of a complete run, including three reports that set each number
                               in the paper beside the value computed here
  figures/                     the figures, as drawn by that run
  supplementaries/             MCMC diagnostics: R-hat and ESS values, energy plots and rank plots
```

Start with `data/DOCUMENTATION.md` for the data and `analysis/README.md` for the code. The paths in the two documents
inside `data/` are written from this repository's root (for example `data/experiment_1/`).

## Where each part of the paper is reproduced

Every script is in `analysis/`; every report is in `analysis/results/`.

| Part of the paper | Scripts | Report |
|---|---|---|
| General Method; samples and exclusions of both experiments | `01_samples.py` | `report.md` |
| Experiment 1: preregistered hypotheses H1 to H6 (Table 1) and sensitivity analyses | `03_bayes.py` | `report.md` |
| Experiment 1: exploratory analyses (difficulty, aggregation rules, majority-shift score) | `02_descriptives.py`, `03_bayes.py`, `04_dc_debates.py` | `report.md` |
| Experiment 2: preregistered hypotheses H1 and H2, sensitivity analyses, permutation tests | `02_descriptives.py`, `03_bayes.py` | `report.md` |
| Figure 2 (majority-shift scores) | `fig_shift.py` | `report.md` |
| Appendix A: stimuli; change in jury accuracy by transcript | `09_appendix_abc.py`, `fig_by_transcript.py` | `appendices_abc_report.md` |
| Appendix B: Experiment 1 diagnostics, posterior predictive checks, sensitivity and exploratory analyses, "surprisingly popular" aggregation, exclusion rules | `03_bayes.py`, `08_bayes_appendix.py`, `09_appendix_abc.py`, `fig_agg.py`, `fig_t2_vs_t1.py` | `appendices_abc_report.md` |
| Appendix C: Experiment 2 design details, diagnostics, posterior predictive checks, sensitivity analyses, exit survey | `03_bayes.py`, `08_bayes_appendix.py`, `09_appendix_abc.py` | `appendices_abc_report.md` |
| Appendix D: debate assistance, judges' starting credence, confidence and calibration, domain knowledge, reading behaviour and time constraints, differences between conditions, majority vote versus individual jurors, domain knowledge versus more judges (cost) | `appendix_data.py`, `06_appendix_numbers.py`, `07_appendix_figures.py` | `appendix_report.md` |
| The pooled paragraph at the end of Experiment 2 Results | `06_appendix_numbers.py` | `appendix_report.md` |
| "R-hat and ESS values, energy plots and rank plots are available on OSF" (Appendices B and C) | | `analysis/supplementaries/` |

## Running the analysis

```
cd analysis
pip install -r requirements.txt      # Python 3.12; R with the logspline package is also needed
python run_all.py
```

`analysis/README.md` gives the requirements in full, running times, what reproduces exactly and what varies from run
to run, and the few numbers that cannot be computed from the public data.

## Related materials

- Experiment 1 preregistration: https://osf.io/43ema/
- Experiment 2 preregistration: https://osf.io/mp958/
- The debate transcripts: https://moduloresearch.com/dcdebates/, described in Recchia, G., Mangat, C. S., Rao, S. S.,
  & Khadkikar, S. (2026). DC-Debates: Difficulty-calibrated debate transcripts as stimuli for scalable oversight
  research with human participants. PsyArXiv. https://osf.io/preprints/psyarxiv/f56sc_v3

## Participants' privacy

Participant IDs are replaced by pseudonyms, and free-text answers about participants' backgrounds are not included.
`data/DOCUMENTATION.md`, section 4.5, lists every step taken.
