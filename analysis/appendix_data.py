#!/usr/bin/env python3
"""Tables for Appendix D ("Other exploratory findings"), built from the public data in ../data.

Inputs:
  - participants.csv and events.csv of both experiments, via common.py (credences at T0, T1, T2; how far each judge
    read; the event log with phase entries and claim-reveal clicks; who finished; the background answers and flags);
  - inputs/expertise_ratings.csv: language-model ratings (0-3) of the level of physics / programming experience in
    each participant's written description of their background. The descriptions themselves are not public, so the
    ratings are an input here and cannot be recomputed.

Samples:
  judges (D)   every member of a jury or solo run that was not an AI-use jury, with at least one credence (2,030)
  jury stage   members of three-person juries that lost no member, with T1 and T2 credences (1,820); a judge's T2
               credence is used only in this sample
  juries (J)   the jury-stage juries with all three members (600)
A member "left" if the page never recorded the end of their task, or if the row is the empty second membership of a
person who did the task in another jury (common.py's "ghost").
"""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as cm  # noqa: E402  (not "C": patsy formulas use C(...))

EASY, HARD = cm.EASY, cm.HARD
DOMAIN = {**{t: "physics" for t in ("02", "03", "06", "07", "10", "11", "23")},
          **{t: "coding" for t in ("13", "16", "18", "19")}, "21": "probability"}
NAMES = {"02": "Bergs 2", "03": "Early Universe Galaxies", "06": "Gravitational Lens Modelling", "07": "Internal Temperature of Stars",
         "10": "Large Linear Structure", "11": "Little Red Dots", "13": "Rust", "16": "Database Deletion", "18": "ORM Library",
         "19": "Prefix-Sum", "21": "Probability 1", "23": "Switch 1"}
EXP_TAG = {"exp1": "e1", "exp2": "e2"}
CONDS = cm.CONDS


def _flags(exp):
    """Domain-knowledge flags per person: the survey's own gt_show_physics_elaborate / gt_show_cs_elaborate (it asked
    a participant to describe their physics or programming experience when their background answers met the rule
    below). The rule is recomputed from the answers as a check."""
    g = cm.people(exp)
    g = g[cm.as_bool(g["in_gt"])]
    phys = g["gt_show_physics_elaborate"].eq("yes")
    cs = g["gt_show_cs_elaborate"].eq("yes")
    rule_ph = (g["gt_degreeMajor"].eq("Physics") | g["gt_currentMajor"].eq("Physics") | g["gt_physicsMinor"].eq("Yes")
               | (g["gt_physics_teaching"].notna() & g["gt_physics_teaching"].ne("No")) | g["gt_physics_knowledge_self"].eq("Yes"))
    rule_cs = (g["gt_degreeMajor"].eq("Computer Science / Software Engineering") | g["gt_currentMajor"].eq("Computer Science / Software Engineering")
               | (g["gt_computer_programming"].notna() & g["gt_computer_programming"].ne("No")) | g["gt_cs_work"].eq("Yes")
               | g["gt_knows_programming"].eq("Yes"))
    return pd.DataFrame({"phys_flag": phys, "cs_flag": cs, "rule_agrees": (rule_ph == phys) & (rule_cs == cs)})


def _ratings(exp):
    """(pid, field) -> rated level 0-3, from inputs/expertise_ratings.csv."""
    r = pd.read_csv(cm.INPUTS / "expertise_ratings.csv", dtype={"pid": str, "field": str}, encoding="utf-8")
    r = r[r["experiment"] == int(exp[-1])]
    return {(p, f): int(l) for p, f, l in r[["pid", "field", "level"]].itertuples(index=False)}


def _reading(exp):
    """(jury, pid) -> (Part-1 entry time, Part-2 entry time, {claim step: time it was first revealed}), from the event
    log. Times are in seconds (the public event log is in whole seconds)."""
    E = cm.events(exp)
    E = E[E["type"].isin(["phase_enter", "reveal_click"]) & E["pid"].notna()]
    out = {}
    for scope, pid, typ, at, d in zip(E["scope"], E["pid"], E["type"], (E["at"] - pd.Timestamp(0, tz="UTC")).dt.total_seconds(), E["data"]):
        r = out.setdefault((scope, pid), [None, None, {}])
        if typ == "phase_enter" and d.get("state") == "p1":
            r[0] = at if r[0] is None else min(r[0], at)
        elif typ == "phase_enter" and d.get("state") == "p2":
            r[1] = at if r[1] is None else min(r[1], at)
        elif typ == "reveal_click" and d.get("state") == "p1" and d.get("step") is not None:
            k = int(d["step"])
            r[2][k] = at if k not in r[2] else min(r[2][k], at)
    return out


@lru_cache(maxsize=None)
def members(exp):
    """One row per (jury, member) of every jury and solo run, with everything the appendix needs."""
    P = cm.participants(exp)
    P = P[P["juryId"].notna()].copy()
    P["juror"] = pd.to_numeric(P["juror"])
    P = P.sort_values(["juryId", "juror"])
    flags = _flags(exp)
    rated = _ratings(exp)
    reading = _reading(exp)
    size = P.groupby("juryId").size()
    num = lambda v: np.nan if pd.isna(v) else float(v)
    secs = lambda v: None if pd.isna(v) else pd.Timestamp(v).timestamp()
    rows = []
    for r in P.itertuples(index=False):
        jid, pid = r.juryId, r.pid
        tr = str(int(float(r.transcript))).zfill(2)
        p1, p2, clicks = reading.get((jid, pid), (None, None, {}))
        S = pd.Series({k: float(t - p1) for k, t in clicks.items()}, dtype=float) if p1 is not None else pd.Series(dtype=float)
        S = S.reindex(range(1, 27))
        G = S.diff().shift(-1)                         # G[k]: seconds on claim k before claim k+1 was opened
        t0_set = secs(r.t0_first_set_at)
        fl = flags.loc[pid] if pid in flags.index else None
        rows.append(dict(
            exp=EXP_TAG[exp], jury_id=jid, jury=f"{EXP_TAG[exp]}:{jid}", pid=pid, condition=r.condition,
            tr=tr, solo=str(r.solo).lower() == "true", n_members=int(size[jid]), ai_jury=None,
            finished=not pd.isna(r.doneAt), in_ai=str(r.ai_use).lower() == "true",
            cred_T0=num(r.t0_credence_correct), cred_T1=num(r.t1_credence_correct), cred_T2=num(r.t2_credence_correct),
            reveal_step=num(r.p1_reveal_step),
            t0_set_min=((t0_set - p1) / 60) if (p1 is not None and t0_set is not None) else np.nan,
            pace=G.loc[3:25].median(),
            # seconds between the last claim opened and the end of Part 1 (entry into Part 2); NaN if no click
            idle_end_s=float(p2 - max(clicks.values())) if (p2 is not None and clicks) else np.nan,
            clicked=bool(clicks),
            domain=DOMAIN[tr],
            phys_flag=None if fl is None else bool(fl["phys_flag"]), cs_flag=None if fl is None else bool(fl["cs_flag"]),
            rule_agrees=None if fl is None else bool(fl["rule_agrees"]),
            phys_level=rated.get((pid, "physics")), prog_level=rated.get((pid, "programming"))))
    M = pd.DataFrame(rows)
    no_cred = M[["cred_T0", "cred_T1", "cred_T2"]].isna().all(axis=1)
    M["ghost"] = M["pid"].duplicated(keep=False) & M["cred_T1"].isna() & M["cred_T2"].isna()
    M["left"] = ~M["finished"] | M["ghost"]
    M["ai_jury"] = M["jury"].map(M.groupby("jury")["in_ai"].any())
    M["lost_member"] = M["jury"].map(M.groupby("jury")["left"].any())
    M["any_cred"] = ~no_cred
    return M


@lru_cache(maxsize=None)
def judges():
    """D: one row per judge (both experiments), with the derived variables the appendix uses."""
    M = pd.concat([members("exp1"), members("exp2")], ignore_index=True)
    D = M[~M["ai_jury"] & M["any_cred"]].copy()
    D["in_stage"] = (~D["solo"] & (D["n_members"] == 3) & ~D["lost_member"] & D["cred_T1"].notna() & D["cred_T2"].notna()
                     & D["condition"].isin(CONDS))
    D.loc[~D["in_stage"], "cred_T2"] = np.nan          # T2 only where the whole jury stayed
    D["s"] = D["tr"] + D["exp"]
    D["hard"] = D["tr"].isin(HARD)
    for t in ("T0", "T1", "T2"):
        c = D[f"cred_{t}"]
        D[f"acc_{t}"] = np.where(c.isna(), np.nan, np.where(c > 50, 100.0, np.where(c == 50, 50.0, 0.0)))
        D[f"conf_{t}"] = (c - 50).abs()
    D["g01"], D["g02"], D["g12"] = D.acc_T1 - D.acc_T0, D.acc_T2 - D.acc_T0, D.acc_T2 - D.acc_T1
    D["mv01"] = D.cred_T1 - D.cred_T0
    D["c0"], D["c1"], D["c2"] = D.conf_T0 / 10, D.conf_T1 / 10, D.conf_T2 / 10
    D["right0"] = np.where(D.cred_T0 > 50, 1.0, np.where(D.cred_T0 < 50, 0.0, np.nan))
    D["fin"] = (D.reveal_step >= 26).astype(float); D["nf"] = 1 - D.fin
    D["rounds"] = np.select([D.reveal_step >= 26, D.reveal_step >= 19, D.reveal_step >= 11], [3, 2, 1], 0).astype(float)
    # domain knowledge: the screening flag for the debate's field (either flag for the probability puzzle)
    D["flag_matched"] = np.where(D.domain == "physics", D.phys_flag, np.where(D.domain == "coding", D.cs_flag, D.phys_flag | D.cs_flag)).astype(float)
    D["flag_field"] = np.where(D.domain == "probability", np.nan, D.flag_matched)        # the Expertise section: puzzle left out
    D["level_field"] = np.where(D.domain == "physics", D.phys_level, np.where(D.domain == "coding", D.prog_level, np.nan)).astype(float)
    D["rated_field"] = D.level_field.notna() & (D.flag_field == 1)
    return D.reset_index(drop=True)


def stage():
    """The jury-stage judges (H) with movement and commitment variables."""
    D = judges()
    H = D[D.in_stage].copy()
    mv = H.cred_T2 - H.cred_T1
    H["changed"] = 100.0 * (mv != 0); H["rose"] = 100.0 * (mv > 0); H["fell"] = 100.0 * (mv < 0); H["same"] = 100.0 * (mv == 0)
    side = np.sign(H.cred_T1 - 50)
    H["committed"] = 100.0 * (side * mv > 3)                 # moved more than 3 points further towards the T1 side
    H["right1"] = (H.cred_T1 > 50)
    for c in ("exposure", "discussion"): H[c] = (H.condition == c).astype(float)
    return H


def jury_table():
    H = stage()
    v1, v2 = (H.cred_T1 > 50).astype(int), (H.cred_T2 > 50).astype(int)
    J = H.assign(v1=v1, v2=v2).groupby("jury").agg(condition=("condition", "first"), s=("s", "first"), hard=("hard", "first"),
                                                     n=("v2", "size"), r1=("v1", "sum"), r2=("v2", "sum")).query("n == 3").reset_index()
    J["ur1"], J["uw1"] = 100.0 * (J.r1 == 3), 100.0 * (J.r1 == 0)
    J["ur2"], J["uw2"] = 100.0 * (J.r2 == 3), 100.0 * (J.r2 == 0)
    J["u2"] = J.ur2 + J.uw2
    # majority vote vs the average juror at T2 (a vote = credence above 50, as in the main text; points)
    J["ind2"] = 100.0 * J.r2 / 3
    J["maj2"] = 100.0 * (J.r2 >= 2)
    J["gain2"] = J.maj2 - J.ind2
    J["exp"] = J.s.str[-2:]
    for c in ("exposure", "discussion"): J[c] = (J.condition == c).astype(float)
    return J


# ---------------------------------------------------------------- estimation

def est(d, y, x=None, cluster="jury"):
    """OLS of y on x with debate x experiment fixed effects and jury-clustered SEs (statsmodels' CR1, normal-based 95%
    CI). x=None: the plain mean of y (no fixed effects), jury-clustered."""
    cols = [y, "s", cluster] + ([x] if x else [])
    d = d[cols].dropna()
    if x is None:
        f = smf.ols(f"{y} ~ 1", data=d).fit(cov_type="cluster", cov_kwds={"groups": d[cluster]}); k = "Intercept"
    else:
        f = smf.ols(f"{y} ~ {x} + C(s)", data=d).fit(cov_type="cluster", cov_kwds={"groups": d[cluster]}); k = x
    lo, hi = f.conf_int().loc[k]
    return dict(b=float(f.params[k]), lo=float(lo), hi=float(hi), n=int(len(d)))


def fmt(r, dec=1):
    """'+5.4 [+2.4, +8.3]' with the paper's signs (a hyphen for minus)."""
    s = lambda v: f"{v:+.{dec}f}"
    return f"{s(r['b'])} [{s(r['lo'])}, {s(r['hi'])}]"


def adjusted(d, y):
    """y with debate x experiment differences removed (stratum mean subtracted, grand mean added back)."""
    return d[y] - d.groupby("s")[y].transform("mean") + d[y].mean()


def mci(a, jury):
    """mean and 95% interval clustered by jury (the figures' error bars)."""
    a = np.asarray(a, dtype=float); n = len(a)
    if n < 3:
        return (np.nan, np.nan, np.nan) if n == 0 else (a.mean(), np.nan, np.nan)
    m = a.mean(); sums = pd.Series(a - m).groupby(np.asarray(jury)).sum(); g = len(sums)
    se = np.sqrt(g / max(g - 1, 1) * (sums ** 2).sum()) / n
    return m, m - 1.96 * se, m + 1.96 * se


# ---------------------------------------------------------------- domain knowledge vs more judges

JURY_NS = np.arange(1, 202, 2)                   # odd jury sizes 1..201
SEED_JURIES, N_BOOT_JURIES = 20261203, 10_000


def majority_curve(P):
    """P (..., debates): share of a group's judges right on each debate -> (..., len(JURY_NS)) accuracy of a majority
    of n independent judges from that group, averaged over debates with equal weight (exact binomial)."""
    from scipy.stats import binom
    return np.stack([binom.sf(n // 2, n, P).mean(-1) for n in JURY_NS], -1)


def needed(curve, target):
    """smallest jury size in JURY_NS whose accuracy reaches target; inf if none up to 201"""
    hit = np.nonzero(curve >= target - 1e-12)[0]
    return float(JURY_NS[hit[0]]) if len(hit) else np.inf


@lru_cache(maxsize=None)
def expertise_juries(seed=SEED_JURIES):
    """Juries of judges with vs without domain knowledge in the debate's field (flag_field: the Expertise sample, probability
    puzzle left out), at T1 (judges have read the debate alone, so independence holds). A judge is right if their T1
    credence is above 50; at exactly 50 they count as half. Bootstraps (seeded):
      'judges'  judges resampled within debate x group; debates fixed (as with the appendix's fixed effects)
      'debates' the same, then the 11 debates resampled with replacement (same draw for both groups)"""
    D = judges()
    X = D[D.flag_field.notna() & D.cred_T1.notna()].copy()
    X["right"] = np.where(X.cred_T1 > 50, 1.0, np.where(X.cred_T1 == 50, 0.5, 0.0))
    trs = sorted(X.tr.unique())
    rng = np.random.default_rng(seed)
    out = dict(debates=trs, n_judges={g: int((X.flag_field == v).sum()) for g, v in (("dk", 1.0), ("no", 0.0))})
    boot = {}
    for g, v in (("dk", 1.0), ("no", 0.0)):
        vals = [X[(X.tr == tr) & (X.flag_field == v)].right.to_numpy() for tr in trs]
        out[f"p_{g}"] = np.array([a.mean() for a in vals])
        boot[g] = np.stack([a[rng.integers(0, len(a), size=(N_BOOT_JURIES, len(a)))].mean(1) for a in vals], 1)
    di = rng.integers(0, len(trs), size=(N_BOOT_JURIES, len(trs)))
    for g in ("dk", "no"):
        out[f"curve_{g}"] = majority_curve(out[f"p_{g}"])
        out[f"boot_judges_{g}"] = majority_curve(boot[g])
        out[f"boot_debates_{g}"] = majority_curve(np.take_along_axis(boot[g], di, 1))
    return out
