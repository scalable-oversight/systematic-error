#!/usr/bin/env python3
"""The Bayesian fits that only Appendices B and C report, fitted to the public data.

03_bayes.py holds the fits behind the main text (with their diagnostics and posterior predictive checks). This
script adds the remaining ones, with the same models, priors, sampler ladder and Bayes-factor code (imported from
03_bayes.py):

  Experiment 1 (Appendix B, "Exclusion rule ambiguities")
    lin_ai        the H1-H3 model with the five AI-use juries kept (302 juries)
    h6_readings   the H6 model under the other readings of "fewer than 3 participants":
                    keep_all      every member with both credences, of every three-person jury that is not AI-use
                    drop_left_p1  the same without the juries in which a member left during Part 1
                    drop_any_gap  the same without every jury with a missing member or credence (= the H1-H5 juries)
                  (the reading the paper uses, dropping every jury that lost a member, is "h6" in 03_bayes.py)
  Experiment 2 (Appendix C)
    shift2_dlog   the majority-shift model with the log-odds outcome, contrast prior N(0, 0.4)
    shift2_ai     the main model with the four AI-use juries kept (311 juries)

    python 08_bayes_appendix.py [--only lin_ai,...] [--quick]      ->  results/bayes_appendix.json, results/diagnostics/
"""
import argparse
import importlib.util
import json
import logging
import warnings
from pathlib import Path

import common as C

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("bayes03", HERE / "03_bayes.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)

SECTIONS = ["lin_ai", "h6_readings", "shift2_dlog", "shift2_ai"]


def h6_sample(M, reading):
    """Members with both credences, in three-person juries that are not AI-use juries, under one reading of the
    preregistered rule that drops 'participants on juries containing fewer than 3 participants'."""
    H = M[~M["solo"] & ~M["ai_use"] & M["c1"].notna() & M["c2"].notna()]
    if reading == "drop_left_p1":
        H = H[~H["left_in_p1"]]
    elif reading == "drop_any_gap":
        H = H[~H["lost_member"] & ~H["missing_credence"]]
    elif reading != "keep_all":
        raise ValueError(reading)
    H = H.copy().reset_index(drop=True)
    H["v2"] = H["v2"].astype(int)
    for c in C.CONDS:
        H[c] = (H["condition"] == c).astype(float)
    return H


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", default=",".join(SECTIONS))
    ap.add_argument("--quick", action="store_true", help="smoke test: 1,000 draws, no ladder (results not saved)")
    a = ap.parse_args()
    B.QUICK = a.quick
    only = a.only.split(",")
    warnings.filterwarnings("ignore", category=FutureWarning)
    logging.getLogger("pymc").setLevel(logging.ERROR)
    path = C.RESULTS / "bayes_appendix.json"
    R = json.loads(path.read_text(encoding="utf-8")) if path.exists() and not a.quick else {}

    def done(name, value):
        R[name] = value
        R["software"] = B.software()
        if not a.quick:
            C.save("bayes_appendix", R)

    if "lin_ai" in only:
        print("H1-H3 with the AI-use juries kept", flush=True)
        _, J = C.analysed("exp1", include_ai=True)
        r = B.fit(B.lin_model(J, 0.4), B.E1, B.SEED1, 0.4, "lin + AI-use juries")[0]
        done("lin_ai", r | dict(juries=len(J)))
    if "h6_readings" in only:
        print("H6 under the other readings of the exclusion rule", flush=True)
        M, _ = C.tables("exp1")
        out = {}
        for reading in ("keep_all", "drop_left_p1", "drop_any_gap"):
            H = h6_sample(M, reading)
            r = B.fit(B.h6_model(H), B.E1, B.SEED1, 1.0, f"h6 {reading}")[0]
            out[reading] = r | dict(jurors=len(H), juries=int(H["jury"].nunique()))
            done("h6_readings", out)
    if "shift2_dlog" in only:
        print("Experiment 2: log-odds outcome", flush=True)
        _, J = C.analysed("exp2")
        done("shift2_dlog", B.fit(B.shift_model(J, 0.4, y="dlog"), B.E2, B.SEED2, 0.4, "shift exp2 dlog")[0])
    if "shift2_ai" in only:
        print("Experiment 2: AI-use juries kept", flush=True)
        _, J = C.analysed("exp2", include_ai=True)
        r = B.fit(B.shift_model(J, 0.2), B.E2, B.SEED2, 0.2, "shift exp2 + AI-use juries")[0]
        done("shift2_ai", r | dict(juries=len(J)))


if __name__ == "__main__":
    main()
