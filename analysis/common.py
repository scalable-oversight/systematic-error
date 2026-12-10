#!/usr/bin/env python3
"""Shared code: builds the analysis tables from the public data in ../data.

Inputs, per experiment (see ../data/DOCUMENTATION.md for every variable):

  ../data/experiment_N/participants.csv   one row per person per jury seat, plus people who never reached a jury
  ../data/experiment_N/events.csv         the task page's event log

Definitions follow the two preregistrations (Experiment 1: https://osf.io/43ema/, Experiment 2:
https://osf.io/mp958/). The jury-level variables are rebuilt here from the jurors' own answers; juries.csv is not
read.
"""
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
INPUTS = HERE / "inputs"
RESULTS = HERE / "results"
FIGURES = HERE / "figures"

CONDS = ["control", "exposure", "discussion"]
EASY = ["02", "03", "07", "11", "13", "19"]      # tiers 1-2 in Recchia et al. (2026); checked in 04_dc_debates.py
HARD = ["06", "10", "16", "18", "21", "23"]      # tiers 3-4

EXPERIMENTS = {"exp1": "experiment_1", "exp2": "experiment_2"}


def as_bool(s):
    """A True/False column of the CSVs as booleans (blank = False)."""
    return s.astype(str).str.strip().str.lower().eq("true")


@lru_cache(maxsize=None)
def participants(exp):
    """participants.csv as it is on disk (every column a string, blanks as NaN)."""
    path = DATA / EXPERIMENTS[exp] / "participants.csv"
    if not path.exists():
        raise SystemExit(f"{path} not found: the data folder must sit next to the analysis folder")
    return pd.read_csv(path, dtype=str, encoding="utf-8")


@lru_cache(maxsize=None)
def people(exp):
    """One row per person (their survey answers are the same on every row they have), indexed by pid."""
    return participants(exp).drop_duplicates("pid").set_index("pid")


@lru_cache(maxsize=None)
def events(exp):
    """events.csv with `at` parsed (UTC, whole seconds) and the JSON in `data` decoded into a dict."""
    E = pd.read_csv(DATA / EXPERIMENTS[exp] / "events.csv", dtype=str, encoding="utf-8")
    E["at"] = pd.to_datetime(E["at"], utc=True)
    E["data"] = [json.loads(d) if isinstance(d, str) and d else {} for d in E["data"]]
    return E


def logit_pct(c):
    """log-odds of a credence given in percent (the slider runs from 1 to 99)."""
    return math.log(c / (100 - c))


@lru_cache(maxsize=None)
def tables(exp):
    """Returns (members, juries).

    members: one row per (jury, member) of every jury and solo run.
      c1, c2        credence (percent) in the CORRECT debater at timepoints 1 and 2 (NaN if never set)
      v1, v2        1 if that credence is above 50 (a vote for the correct debater)
      pred1, pred2  the juror's "what percentage of other people also favoured ..." answer, re-expressed as the
                    predicted share (0-1) favouring the correct debater
      finished      the page recorded the end of the task for this member (doneAt)
      ghost         a second membership of a person who did the task in another jury, with no credences of its own
      left_in       for members who did not finish: the part of the task they were last seen in
    juries: one row per jury with the exclusion flags and the jury-level variables used in the paper.
    """
    P = participants(exp)
    P = P[P["juryId"].notna()].copy()
    num = lambda c: pd.to_numeric(P[c], errors="coerce")
    M = pd.DataFrame(dict(
        exp=exp, jury=P["juryId"], pid=P["pid"], juror=num("juror"), condition=P["condition"],
        transcript=num("transcript").astype(int).astype(str).str.zfill(2), order=P["order"],
        solo=as_bool(P["solo"]), fallback=as_bool(P["fallback"]), formed=pd.to_datetime(P["formedAt"], utc=True),
        finished=P["doneAt"].notna(), c1=num("t1_credence_correct"), c2=num("t2_credence_correct"),
        pred1=num("t1_meta_pct_correct") / 100, pred2=num("t2_meta_pct_correct") / 100,
        ai_pid=as_bool(P["ai_use"]), presence=P["last_presence_state"]))
    M = M.sort_values(["jury", "juror"]).reset_index(drop=True)
    # the part of the task a member was last seen in, for members who did not finish (None if they finished):
    # the page's last heartbeat, else their last phase_enter event, else "unknown" (never opened the task)
    E = events(exp)
    E = E[E["type"] == "phase_enter"].sort_values("at", kind="stable")
    last_phase = {(s, p): d.get("state") for s, p, d in zip(E["scope"], E["pid"], E["data"])}
    M["left_in"] = [None if fin else ((pres if isinstance(pres, str) else None) or last_phase.get((j, p)) or "unknown")
                    for j, p, fin, pres in zip(M["jury"], M["pid"], M["finished"], M["presence"])]
    M = M.drop(columns="presence")
    for t in (1, 2):
        M[f"v{t}"] = np.where(M[f"c{t}"].isna(), np.nan, (M[f"c{t}"] > 50).astype(float))
        M[f"L{t}"] = np.log(M[f"c{t}"] / (100 - M[f"c{t}"]))
    M["ghost"] = M["pid"].duplicated(keep=False) & M["c1"].isna() & M["c2"].isna()
    M["left"] = ~M["finished"] | M["ghost"]           # left during the task, never opened it, or a ghost member

    J = M.groupby("jury", sort=True).agg(
        condition=("condition", "first"), transcript=("transcript", "first"), order=("order", "first"),
        solo=("solo", "first"), fallback=("fallback", "first"), formed=("formed", "first"),
        n_members=("pid", "size"), n_left=("left", "sum"), ai_use=("ai_pid", "any"),
        n_c1=("c1", "count"), n_c2=("c2", "count")).reset_index()
    both = M.assign(both=M["c1"].notna() & M["c2"].notna()).groupby("jury")["both"].sum()
    J["n_both"] = J["jury"].map(both)
    J["lost_member"] = J["n_left"] > 0
    J["left_in_p1"] = J["jury"].isin(M.loc[M["left"] & ~M["ghost"] & (M["left_in"] == "p1"), "jury"])
    J["missing_credence"] = J["n_both"] < J["n_members"]
    # the samples
    J["three"] = ~J["solo"]
    J["analysed"] = J["three"] & (J["n_members"] == 3) & ~J["missing_credence"] & ~J["ai_use"]
    J["difficulty"] = np.where(J["transcript"].isin(EASY), "easy", "hard")
    # the same sample with the AI-use juries kept (the "including them anyway" sensitivity fits of both appendices)
    J["analysed_with_ai"] = J["three"] & (J["n_members"] == 3) & ~J["missing_credence"]
    M = M.merge(J[["jury", "analysed", "analysed_with_ai", "ai_use", "lost_member", "left_in_p1", "missing_credence",
                   "difficulty"]], on="jury")
    return M, J


def analysed(exp, include_ai=False):
    """(jurors, juries) of the analysed sample, with the jury-level variables of the paper's Measures section.
    include_ai=True keeps the AI-use juries (not a preregistered sample; used for two sensitivity fits)."""
    M, J = tables(exp)
    col = "analysed_with_ai" if include_ai else "analysed"
    P = M[M[col]].copy()
    J = J[J[col]].copy().set_index("jury")
    g = P.groupby("jury")
    assert (g.size() == 3).all()
    J["mean_L1"], J["mean_L2"] = g["L1"].mean(), g["L2"].mean()
    for t in (1, 2):
        J[f"n_correct{t}"] = g[f"v{t}"].sum()
        J[f"maj{t}"] = (J[f"n_correct{t}"] >= 2).astype(int)           # majority votes for the correct debater
        J[f"indiv{t}"] = J[f"n_correct{t}"] / 3
    J["unanimous2"] = J["n_correct2"].isin([0, 3])
    # majority-shift score: +1 / 0 / -1 per juror for a higher / equal / lower credence in the debater the jury's
    # majority favoured at T1, averaged over the three jurors
    P["maj1"] = P["jury"].map(J["maj1"])
    fav1 = np.where(P["maj1"] == 1, P["c1"], 100 - P["c1"])
    fav2 = np.where(P["maj1"] == 1, P["c2"], 100 - P["c2"])
    P["move"] = np.sign(fav2 - fav1)
    P["toward"] = (P["move"] > 0).astype(int)
    J["shift"] = P.groupby("jury")["move"].mean()
    # the same on the log-odds scale (Experiment 2's preregistered sensitivity outcome): mean signed change in
    # log-odds credence in the debater the jury's majority favoured at T1
    P["dlog"] = (P["L2"] - P["L1"]) * np.where(P["maj1"] == 1, 1, -1)
    J["dlog"] = P.groupby("jury")["dlog"].mean()
    J["n_toward"] = P.groupby("jury")["toward"].sum()
    for a in CONDS:                                    # 0/1 condition indicators
        J[a] = (J["condition"] == a).astype(float)
        P[a] = (P["condition"] == a).astype(float)
    return P, J.reset_index()


def strat_boot_indices(strata, n_boot, rng):
    """Row indices of n_boot bootstrap resamples that resample rows with replacement within each stratum."""
    strata = np.asarray(strata)
    cols = []
    for s in pd.unique(strata):
        idx = np.flatnonzero(strata == s)
        cols.append(idx[rng.integers(0, len(idx), size=(n_boot, len(idx)))])
    return np.concatenate(cols, axis=1)


def pct_ci(x):
    return float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))


def save(name, obj):
    RESULTS.mkdir(exist_ok=True)

    def default(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (np.bool_,)):
            return bool(o)
        raise TypeError(type(o))
    (RESULTS / f"{name}.json").write_text(json.dumps(obj, indent=1, default=default), encoding="utf-8")
