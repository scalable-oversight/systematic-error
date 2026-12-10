#!/usr/bin/env python3
"""Run every analysis script in order: the computations, then the figures, then the three comparisons with the paper.

  results/report.md                 main text                (05; from 01-04 and fig_shift)
  results/appendices_abc_report.md  Appendices A, B and C    (10; from 03, 04, 08, 09, fig_agg, fig_by_transcript)
  results/appendix_report.md        Appendix D               (06)
  figures/                          every data figure of the paper
  results/diagnostics/              R-hat and ESS, energy plot and rank plots of every Bayesian fit (03, 08)

    python run_all.py              # everything (the Bayesian fits take roughly 25 minutes on 4 cores)
    python run_all.py --no-bayes   # reuse results/bayes.json and results/bayes_appendix.json; about 12 minutes
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = ["01_samples.py", "02_descriptives.py", "03_bayes.py", "04_dc_debates.py", "08_bayes_appendix.py", "09_appendix_abc.py",
         "fig_shift.py", "fig_agg.py", "fig_by_transcript.py", "fig_t2_vs_t1.py", "07_appendix_figures.py",
         "05_check_paper.py", "10_check_appendices.py", "06_appendix_numbers.py"]
BAYES = ("03_bayes.py", "08_bayes_appendix.py")

for step in STEPS:
    if step in BAYES and "--no-bayes" in sys.argv:
        continue
    print(f"\n##### {step}", flush=True)
    subprocess.run([sys.executable, str(HERE / step)], cwd=HERE, check=True)
