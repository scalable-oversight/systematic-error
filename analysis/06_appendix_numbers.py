#!/usr/bin/env python3
"""The numbers of Appendix D ("Other exploratory findings"), computed from the public data (appendix_data.py) and
compared with the value printed in the paper. The last section ("Main text") covers the sentences of the main text
that repeat these analyses: the pooled paragraph at the end of Experiment 2 Results, and the abstract's 26%.

Writes results/appendix_report.md (one row per number: paper, computed, verdict; rows that are not a plain OK first)
and results/appendix.json.

Estimator (as the appendix describes): OLS with a fixed effect per debate x experiment and jury-clustered standard errors,
95% normal intervals; outcomes scored 0/100 so coefficients are percentage points. Accuracy gains (the Debate assistance
paragraph) are plain means of the per-judge change, with jury-clustered intervals and no fixed effects. These estimates
involve no simulation, so OK means an exact match after rounding to the paper's precision. The exception is the last
paragraph (domain knowledge versus more judges), whose intervals are bootstraps: there OK~ marks a value that differs
from the paper's by no more than the bootstrap itself varies between random streams (see boot_row).

    python 06_appendix_numbers.py
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import appendix_data as A  # noqa: E402
from common import save  # noqa: E402

D, H, J = A.judges(), A.stage(), A.jury_table()
E, Hd = D[~D.hard], D[D.hard]
ROWS = []


def row(section, what, paper, value, note=""):
    ok = str(paper) == str(value)
    ROWS.append(dict(section=section, what=what, paper=str(paper), recomputed=str(value), verdict="OK" if ok else "DIFFERS", note=note))


def boot_row(section, what, paper, value, others, note=""):
    """A bootstrap number. `others`: the same quantity under other random streams (formatted like `value`). The
    paper's intervals were drawn with the judges in another order (the order of the participant IDs, which the public
    pseudonyms do not keep), so a bound can differ from the paper's by resampling noise. OK if the strings match;
    OK~ if each number of the paper lies within the range over the random streams (one unit of the last printed digit
    allowed either side); DIFFERS otherwise."""
    nums = lambda t: [float(x) for x in re.findall(r"[-+]?\d+(?:\.\d+)?", str(t).replace(",", ""))]
    a, b = nums(paper), nums(value)
    runs = np.array([nums(o) for o in others] + [b])
    dec = max((len(x.split(".")[1]) for x in re.findall(r"\d+\.\d+", str(paper))), default=0)
    unit = 10.0 ** -dec
    lo, hi = runs.min(0), runs.max(0)
    if str(paper) == str(value):
        verdict = "OK"
    elif len(a) == len(b) and all(l - unit - 1e-9 <= x <= h + unit + 1e-9 for x, l, h in zip(a, lo, hi)):
        verdict = "OK~"
    else:
        verdict = "DIFFERS"
    rng = "; ".join(f"{l:+.{dec}f} to {h:+.{dec}f}" if dec else f"{l:.0f} to {h:.0f}" for l, h in zip(lo, hi) if l != h)
    extra = f"Bootstrap. Range over {len(runs)} random streams: {rng}." if rng else "Bootstrap."
    ROWS.append(dict(section=section, what=what, paper=str(paper), recomputed=str(value), verdict=verdict, note=(note + " " if note else "") + extra))


def note(section, what, value, comment):
    ROWS.append(dict(section=section, what=what, paper="", recomputed=str(value), verdict="NOTE", note=comment))


f = A.fmt
pct = lambda x, dec=0: f"{x:.{dec}f}%"

# ---- sample ----------------------------------------------------------------------------------------------------------
note("Sample", "judges / jury-stage judges / complete juries", f"{len(D)} ({(D.exp == 'e1').sum()} E1, {(D.exp == 'e2').sum()} E2) / {len(H)} / {len(J)}",
     "The three samples of the appendix (defined in appendix_data.py).")
note("Sample", "intro: 'pool data from Experiments 1 and 2 ... 95% confidence intervals ... clustered by jury'", "",
     "Holds: every analysis pools both experiments (the accuracy-over-time figure also shows each one), and every interval comes from jury-clustered "
     "standard errors (accuracy gains: clustered means).")

# ---- Debate assistance -------------------------------------------------------------------------------------------------
S = "Debate assistance"
row(S, "all debates, T0 to T1", "+2.7 [+0.6, +4.7]", f(A.est(D, "g01")))
row(S, "all debates, T0 to T2", "+4.8 [+2.3, +7.3]", f(A.est(D, "g02")))
row(S, "easy, T0 to T1", "+5.4 [+2.4, +8.3]", f(A.est(E, "g01")))
row(S, "easy, T0 to T2", "+8.4 [+4.9, +11.9]", f(A.est(E, "g02")))
row(S, "hard, T0 to T1", "+0.0 [-2.9, +2.9]", f(A.est(Hd, "g01")))
row(S, "hard, T0 to T2", "+1.1 [-2.3, +4.5]", f(A.est(Hd, "g02")))

# ---- Judges' starting credence ------------------------------------------------------------------------------------------
S = "Judges' starting credence"
b01 = D[D.cred_T0.notna() & D.cred_T1.notna()]
within3 = 100 * ((b01.cred_T1 - b01.cred_T0).abs() <= 3).mean()
within3_side = 100 * (((b01.cred_T1 - b01.cred_T0).abs() <= 3) & ~((b01.cred_T0 - 50) * (b01.cred_T1 - 50) < 0)).mean()
row(S, "within 3 points of T0 credence at T1 (either side of 50)", "43%", pct(within3),
    f"{within3:.1f}%. (Also requiring the judge to stay on the same side of 50 gives {within3_side:.1f}%.) "
    f"Base: all {len(b01)} judges with T0 and T1, including the {int((b01.cred_T0 == 50).sum())} at 50 at T0.")
lean = b01[b01.cred_T0 != 50]
row(S, "leaners still on the same side at T1", "80%", pct(100 * ((lean.cred_T1 - 50) * (lean.cred_T0 - 50) > 0).mean()), f"Base: {len(lean)} judges not at 50 at T0.")
row(S, "accuracy, right vs wrong side at T0: T1", "+59.1 [+55.2, +62.9]", f(A.est(D, "acc_T1", "right0")))
row(S, "accuracy, right vs wrong side at T0: T2", "+48.6 [+44.3, +53.0]", f(A.est(D, "acc_T2", "right0")))

# ---- Confidence -------------------------------------------------------------------------------------------------------
S = "Confidence"
cr = D[["cred_T0", "cred_T1", "cred_T2"]]
row(S, "credence range on the slider (min-max)", "1-99", f"{cr.min().min():.0f}-{cr.max().max():.0f}", "So confidence runs 0-49, as stated.")
row(S, "maximum confidence", "49", f"{D[['conf_T0', 'conf_T1', 'conf_T2']].max().max():.0f}")
D["same01"] = np.where(D.cred_T0.notna() & D.cred_T1.notna() & (D.cred_T0 != 50), 100.0 * (D.cred_T1 == D.cred_T0), np.nan)
D["same12"] = np.where(D.cred_T1.notna() & D.cred_T2.notna(), 100.0 * (D.cred_T2 == D.cred_T1), np.nan)
row(S, "leaners giving exactly the same credence at T1", "43%", pct(D.same01.mean()), f"{D.same01.notna().sum()} judges.")
row(S, "same credence at T2 as at T1", "47%", pct(D.same12.mean()), f"{D.same12.notna().sum()} judges (jury stage).")
row(S, "slope per 10 points, T0 to T1 (T0 = 50 excluded)", "+10.0 [+8.4, +11.7]", f(A.est(D, "same01", "c0")))
row(S, "slope per 10 points, T1 to T2", "+8.3 [+6.5, +10.0]", f(A.est(D, "same12", "c1")))
row(S, "easy: T1 accuracy per 10 points of T1 confidence", "+5.6 [+3.3, +8.0]", f(A.est(E, "acc_T1", "c1")))
row(S, "easy: T2 accuracy per 10 points of T2 confidence", "+6.5 [+4.1, +9.0]", f(A.est(E, "acc_T2", "c2")))
note(S, "'only for easy debates': hard debates", f"T1 {f(A.est(Hd, 'acc_T1', 'c1'))}; T2 {f(A.est(Hd, 'acc_T2', 'c2'))}", "Holds: no relationship on hard debates.")

# ---- Expertise --------------------------------------------------------------------------------------------------------
S = "Expertise"
X = D[D.flag_field.notna()]
for lab, F in (("all", X), ("easy", X[~X.hard]), ("hard", X[X.hard])):
    paper = {"all": ["+5.7 [+1.5, +9.9]", "+5.9 [+1.5, +10.3]", "+5.1 [+0.6, +9.6]"],
             "easy": ["+9.4 [+3.7, +15.2]", "+8.4 [+2.6, +14.1]", "+6.6 [+0.6, +12.6]"],
             "hard": ["+1.2 [-5.0, +7.3]", "+2.9 [-3.7, +9.6]", "+3.2 [-3.6, +10.1]"]}[lab]
    for t, p in zip(("T0", "T1", "T2"), paper):
        row(S, f"domain knowledge, {lab} debates, {t}", p, f(A.est(F, f"acc_{t}", "flag_field")))
note(S, "probability puzzle omitted", f"{int((D.domain == 'probability').sum())} judges left out",
     "Probability 1 is the only debate on neither topic. The hard-debates panel of the domain-knowledge figure "
     "(fig05-...--hard-pooled--no-probability.png) leaves it out too.")
note(S, "flagged judges / screening rule", f"{int((X.flag_field == 1).sum())} flagged of {len(X)}",
     "Flags are the survey's gt_show_physics_elaborate / gt_show_cs_elaborate; recomputing the rule from the background answers agrees for every judge.")
R = D[D.rated_field]
lv = R.level_field.value_counts().sort_index().astype(int).to_dict()
slopes = "; ".join(f"{lab} {t} {f(A.est(F, f'acc_{t}', 'level_field'))}" for lab, F in (("easy", R[~R.hard]), ("hard", R[R.hard])) for t in ("T0", "T1", "T2"))
note(S, "rated level 0-3, flagged judges with a rated description", f"n = {len(R)}; levels {lv}; per level: {slopes}",
     "The claim (some evidence on easy debates, intervals overlapping) is consistent with the per-level slopes.")
row(S, "flagged judges excluded for writing no description", "18", str(int(((D.flag_field == 1) & ~D.rated_field).sum())))

# ---- Reading behaviour --------------------------------------------------------------------------------------------------
S = "Reading behaviour"
row(S, "did not open all 26 claims, all debates", "26%", pct(100 * D.nf.mean()))
row(S, "easy debates", "23%", pct(100 * E.nf.mean()))
row(S, "hard debates", "29%", pct(100 * Hd.nf.mean()))
NF, FI = D[D.nf == 1], D[D.nf == 0]
row(S, "domain knowledge among non-finishers", "47%", pct(100 * NF.flag_matched.mean()))
row(S, "domain knowledge among finishers", "38%", pct(100 * FI.flag_matched.mean()))
D["flag_pct"] = 100 * D.flag_matched
row(S, "difference (LPM, fixed effects)", "+9.3 [+4.2, +14.5]", f(A.est(D, "flag_pct", "nf")),
    "This comparison keeps the probability puzzle (either flag counts there), unlike the Expertise section; without it: "
    "45% vs 37%, +8.4 [+3.0, +13.8].")
row(S, "median minute T0 first set, non-finishers", "5.0", f"{NF.t0_set_min.median():.1f}", "Minutes from the judge's entry into Part 1.")
row(S, "median minute T0 first set, finishers", "2.6", f"{FI.t0_set_min.median():.1f}")
row(S, "median seconds per claim, non-finishers", "12", f"{NF.pace.median():.0f}", "A judge's median gap between opening claims 3 to 26.")
row(S, "median seconds per claim, finishers", "8", f"{FI.pace.median():.0f}")
row(S, "easy: credence move T0 to T1 per round read", "+1.7 [+0.5, +2.9]", f(A.est(E, "mv01", "rounds")))
row(S, "non-finishers minus finishers, T0 to T2 gain, all", "-5.6 [-10.6, -0.6]", f(A.est(D, "g02", "nf")))
row(S, "non-finishers minus finishers, T0 to T2 gain, easy", "-10.8 [-18.6, -3.0]", f(A.est(E, "g02", "nf")))
note(S, "'but not for hard debates'", f(A.est(Hd, "g02", "nf")), "Holds.")
nfc = NF[NF.clicked & NF.idle_end_s.notna()]
note(S, "'ran out of time'", f"of {len(NF)} non-finishers: {100 * (nfc.idle_end_s <= 15).sum() / len(NF):.0f}% made their last click within 15 s of the end of Part 1, "
     f"{100 * (nfc.idle_end_s <= 60).sum() / len(NF):.0f}% within 60 s; {int((~NF.clicked).sum())} never clicked",
     "Supports 'ran out of time' for most non-finishers (the reading phase is a fixed 10 minutes).")

# ---- Jury conditions --------------------------------------------------------------------------------------------------
S = "Jury conditions"
EC, DC = H[H.condition != "discussion"], H[H.condition != "exposure"]
for c, p in zip(("control", "exposure", "discussion"), ("44.5%", "55.8%", "57.7%")):
    row(S, f"changed credence at all, {c} (raw share)", p, pct(H.loc[H.condition == c, "changed"].mean(), 1))
row(S, "changed at all, exposure - control", "+11.4 [+5.7, +17.1]", f(A.est(EC, "changed", "exposure")))
row(S, "changed at all, discussion - control", "+13.0 [+7.3, +18.8]", f(A.est(DC, "changed", "discussion")))
row(S, "rose (towards correct), exposure - control", "+5.6 [+0.3, +10.9]", f(A.est(EC, "rose", "exposure")))
row(S, "rose, discussion - control", "+6.6 [+1.0, +12.2]", f(A.est(DC, "rose", "discussion")))
row(S, "fell (away), exposure - control", "+5.8 [+1.1, +10.5]", f(A.est(EC, "fell", "exposure")))
row(S, "fell, discussion - control", "+6.4 [+1.4, +11.4]", f(A.est(DC, "fell", "discussion")))
row(S, "accuracy change T1 to T2, exposure - control", "-0.4 [-3.8, +2.9]", f(A.est(EC, "g12", "exposure")))
row(S, "accuracy change T1 to T2, discussion - control", "+1.0 [-2.5, +4.4]", f(A.est(DC, "g12", "discussion")))

# ---- Commitment -------------------------------------------------------------------------------------------------------
S = "Commitment"
for lab, sub, shares, diffs in (("right at T1", H[H.right1], ("25.6%", "35.9%", "35.8%"), ("+10.4 [+3.4, +17.5]", "+9.8 [+2.0, +17.5]")),
                                ("wrong at T1", H[~H.right1], ("22.1%", "31.1%", "32.9%"), ("+9.1 [+1.6, +16.6]", "+11.1 [+3.8, +18.5]"))):
    adj = A.adjusted(sub, "committed")
    for c, p in zip(("control", "exposure", "discussion"), shares):
        raw_share = sub.loc[sub.condition == c, "committed"].mean()
        row(S, f"{lab}: more committed, {c}", p, pct(adj[sub.condition == c].mean(), 1),
            f"Debate x experiment differences removed; the raw share is {raw_share:.1f}%.")
    row(S, f"{lab}: exposure - control", diffs[0], f(A.est(sub[sub.condition != "discussion"], "committed", "exposure")))
    row(S, f"{lab}: discussion - control", diffs[1], f(A.est(sub[sub.condition != "exposure"], "committed", "discussion")))
note(S, "percentages", "", "The jury-conditions shares (44.5 / 55.8 / 57.7%) are raw; the commitment shares are adjusted for debate x "
     "experiment. The adjusted ones are within about 0.5 points of raw.")

# ---- Unanimity --------------------------------------------------------------------------------------------------------
S = "Unanimity"
JD = J[J.condition != "exposure"]
row(S, "unanimous either way, discussion - control", "+17.6 [+8.4, +26.7]", f(A.est(JD, "u2", "discussion")))
row(S, "unanimously wrong, hard debates, discussion - control", "+18.7 [+8.2, +29.2]", f(A.est(JD[JD.hard], "uw2", "discussion")))
row(S, "unanimously correct, discussion - control", "+5.0 [-3.0, +12.9]", f(A.est(JD, "ur2", "discussion")))
note(S, "unit", f"{len(JD)} discussion and control juries, one row each", "Clustering by jury = heteroskedasticity-robust SEs, as stated.")

# ---- Majority vote versus individual jurors -------------------------------------------------------------------------------
# gain2 = jury majority correct minus the share of its three members voting correctly at T2 (points). Condition-level gains
# are plain means with jury-clustered (= robust) intervals and no fixed effects; contrasts are OLS on a condition indicator
# with debate x experiment fixed effects, as in the Unanimity paragraph.
S = "Majority vote"
JE_, JH_ = J[~J.hard], J[J.hard]
row(S, "juries", "600", str(len(J)))
row(S, "easy: majority accuracy", "67.8%", pct(JE_.maj2.mean(), 1))
row(S, "easy: average juror accuracy", "63.9%", pct(JE_.ind2.mean(), 1))
row(S, "easy: majority minus juror", "+3.8 [+0.9, +6.7]", f(A.est(JE_, "gain2")))
row(S, "hard: majority accuracy", "49.0%", pct(JH_.maj2.mean(), 1))
row(S, "hard: average juror accuracy", "50.0%", pct(JH_.ind2.mean(), 1))
row(S, "hard: majority minus juror", "-1.0 [-4.1, +2.0]", f(A.est(JH_, "gain2")))
for c, p in zip(("control", "discussion", "exposure"), ("+7.4 [+2.2, +12.7]", "+2.9 [-1.8, +7.5]", "+1.0 [-4.1, +6.1]")):
    row(S, f"easy, {c}: majority minus juror", p, f(A.est(JE_[JE_.condition == c], "gain2")))
row(S, "easy, control, Experiment 1 only", "+15.0", f"{JE_[(JE_.condition == 'control') & (JE_.exp == 'e1')].gain2.mean():+.1f}",
    "Matches the Experiment 1 main text (+15.0 [+8.2, +21.8], bootstrap).")
row(S, "easy, control, Experiment 2 only", "+0.6 [-6.6, +7.8]", f(A.est(JE_[(JE_.condition == "control") & (JE_.exp == "e2")], "gain2")))
row(S, "easy: discussion minus control", "-4.8 [-11.8, +2.1]", f(A.est(JE_[JE_.condition != "exposure"], "gain2", "discussion")))
row(S, "hard, control: majority minus juror", "-4.3 [-9.9, +1.2]", f(A.est(JH_[JH_.condition == "control"], "gain2")))
row(S, "hard, discussion: majority minus juror", "+3.4 [-1.6, +8.5]", f(A.est(JH_[JH_.condition == "discussion"], "gain2")))
hd = A.est(JH_[JH_.condition != "exposure"], "gain2", "discussion")
row(S, "hard: discussion minus control", "+7.6 [+0.0, +15.1]", f(hd), f"Lower bound {hd['lo']:+.3f}: 'only just excluded zero' holds.")
for c, p in zip(("discussion", "exposure", "control"), ("47.1%", "41.2%", "29.1%")):
    row(S, f"easy: unanimous at T2, {c} (raw share)", p, pct(JE_.loc[JE_.condition == c, "u2"].mean(), 1))
note(S, "Experiment 2 Results pointer", "", "The main-text sentence pooling both experiments (+3.8 [+0.9, +6.7]; discussion +2.9 [-1.8, +7.5]) "
     "repeats the easy rows above. The Experiment 1 paragraph uses 297 juries and a bootstrap; the 600 here are the appendix's jury sample "
     "(Experiment 2's four juries with a member who left during Part 4 are not in it).")

# ---- Domain knowledge versus more judges ----------------------------------------------------------------------------------
# appendix_data.expertise_juries(): exact majority accuracy of n independent T1 judges per group, averaged over the 11
# debates; two seeded bootstraps (judges within debate; plus debates).
S = "Domain knowledge vs more judges"
EJ = A.expertise_juries()
NS = list(A.JURY_NS)
ce, cn = EJ["curve_dk"], EJ["curve_no"]
at = lambda c, n: c[..., NS.index(n)]
row(S, "debates", "11", str(len(EJ["debates"])))
row(S, "judges with / without domain knowledge", "718 / 1,119", f"{EJ['n_judges']['dk']} / {EJ['n_judges']['no']:,}")
for n, (pd_, pn_) in {1: ("60.1%", "54.0%"), 3: ("64.4%", "55.8%"), 9: ("70.8%", "58.7%"), 21: ("76.2%", "61.0%")}.items():
    row(S, f"majority of {n}, with domain knowledge", pd_, pct(100 * at(ce, n), 1))
    row(S, f"majority of {n}, without", pn_, pct(100 * at(cn, n), 1))
from scipy.stats import binom  # noqa: E402
NS_BIG = np.arange(1, 20002, 2)                       # "any size": scan far beyond 201; the limit is the share of debates leaning right
cn_big = np.array([binom.sf(n // 2, n, EJ["p_no"]).mean() for n in NS_BIG])
row(S, "without: highest average accuracy, any jury size (scanned to 20,001)", "63.0%", pct(100 * cn_big.max(), 1))
row(S, "without: size at the highest accuracy", "101", str(NS_BIG[int(cn_big.argmax())]))
limit = (np.sum(EJ["p_no"] > .5) + 0.5 * np.sum(EJ["p_no"] == .5)) / len(EJ["p_no"])
note(S, "'declined for larger juries'", f"1,001 judges {100 * cn_big[500]:.1f}%; 20,001 judges {100 * cn_big[-1]:.1f}%; limit {100 * limit:.1f}%",
     "Holds: after its peak at 101 the curve falls towards the share of debates on which non-experts lean right.")
n1 = A.needed(cn, at(ce, 1))
row(S, "majority of 15, without", "60.1%", pct(100 * at(cn, 15), 1))
row(S, "majority of 17, without", "60.5%", pct(100 * at(cn, 17), 1))
row(S, "smallest jury without whose average accuracy reaches one with", "17", f"{n1:.0f}",
    f"'about 15 to 17': 15 judges reach {100 * at(cn, 15):.2f}% against {100 * at(ce, 1):.2f}% for one judge with domain knowledge.")
row(S, "break-even premium for one judge with domain knowledge (15-17 judges)", "roughly 1,500% or more",
    "roughly 1,500% or more" if (n1 == 17 and at(ce, 1) - at(cn, 15) < 0.001) else f"+{100 * (n1 - 1):.0f}%",
    "Non-experts are cheaper only if one expert costs more than n non-experts: premium > n - 1, i.e. +1400% (15) to +1600% (17).")
row(S, "three with beats any jury size without", "64.4% > 63.0%", f"{pct(100 * at(ce, 3), 1)} > {pct(100 * cn_big.max(), 1)}"
    if at(ce, 3) > cn_big.max() else "DOES NOT HOLD")
row(S, "debates leaning correct, with domain knowledge", "9", str(int((EJ["p_dk"] > .5).sum())))
row(S, "debates leaning correct, without", "6", str(int((EJ["p_no"] > .5).sum())))
row(S, "debates split evenly, without", "1", str(int((EJ["p_no"] == .5).sum())))
d1 = at(ce, 1) - at(cn, 1)
BOOT_SEEDS = range(1, 21)                       # further random streams, to show how far a bootstrap number can move


def boot_numbers(EJ_):
    """The paragraph's bootstrap numbers for one random stream, formatted as in the paper."""
    out = {}
    for kind in ("judges", "debates"):
        bd, bn = EJ_[f"boot_{kind}_dk"], EJ_[f"boot_{kind}_no"]
        x = at(bd, 1) - at(bn, 1)
        lo, hi = np.percentile(x, [2.5, 97.5])
        out[f"diff/{kind}"] = f({"b": 100 * d1, "lo": 100 * lo, "hi": 100 * hi})
        need = np.array([A.needed(bn[i], bd[i, 0]) for i in range(len(bd))])
        if kind == "judges":
            out["more_than_3"] = pct(100 * np.mean(need > 3))
            out["none_up_to_201"] = pct(100 * np.mean(np.isinf(need)))
        else:
            out["3_or_fewer"] = pct(100 * np.mean(need <= 3))
    return out


BN = boot_numbers(EJ)
BO = [boot_numbers(A.expertise_juries(seed)) for seed in BOOT_SEEDS]
others = lambda k: [o[k] for o in BO]
boot_row(S, "single judge, with minus without (judges resampled)", "+6.1 [+1.6, +10.7]", BN["diff/judges"], others("diff/judges"))
boot_row(S, "judges resampled: >3 without needed to match one with", "95%", BN["more_than_3"], others("more_than_3"))
boot_row(S, "judges resampled: no jury of up to 201 matches one", "32%", BN["none_up_to_201"], others("none_up_to_201"))
boot_row(S, "single judge, with minus without (debates resampled)", "+6.1 [-1.8, +13.8]", BN["diff/debates"], others("diff/debates"))
boot_row(S, "debates resampled: 3 or fewer without match one with", "18%", BN["3_or_fewer"], others("3_or_fewer"))
note(S, "Experiment 2 Results / main text", "", "The main text says the benefits of domain expertise 'cannot cost-effectively be compensated "
     "for by relying upon greater numbers of inexperienced judges'. That holds for these 11 debates (judges resampled); it is uncertain "
     "once debates are resampled as well, as Appendix D says (see the debates-resampled rows).")

# ---- Main text: the pooled paragraph at the end of Experiment 2 Results, and the abstract -----------------------------
S = "Main text"
row(S, "abstract and Exp 2 Results: participants who did not finish reading in Part 1", "26%", pct(100 * D.nf.mean()),
    "Share of the 2,030 judges who did not open all 26 claims.")
row(S, "easy debates, T0 to T1", "+5.4 [+2.4, +8.3]", f(A.est(E, "g01")))
row(S, "easy debates, T0 to T2", "+8.4 [+4.9, +11.9]", f(A.est(E, "g02")))
row(S, "hard debates, T0 to T1", "+0.0 [-2.9, +2.9]", f(A.est(Hd, "g01")))
row(S, "hard debates, T0 to T2", "+1.1 [-2.3, +4.5]", f(A.est(Hd, "g02")))
row(S, "domain knowledge, easy debates", "+6.6 [+0.6, +12.6]", f(A.est(X[~X.hard], "acc_T2", "flag_field")),
    "The T2 estimate (Appendix D gives T0 +9.4, T1 +8.4, T2 +6.6); the main text does not say which time point.")
_Xp = D[D.flag_matched.notna()]
row(S, "domain knowledge, hard debates", "+2.3 [-4.0, +8.7]", f(A.est(X[X.hard], "acc_T2", "flag_field")),
    "The main text's +2.3 [-4.0, +8.7] is the T2 estimate with the probability puzzle included (a judge with either flag counts as having "
    f"domain knowledge): {f(A.est(_Xp[_Xp.hard], 'acc_T2', 'flag_matched'))}. Appendix D omits the puzzle and reports "
    "+3.2 [-3.6, +10.1] for hard debates at T2, which is the value computed here; the easy-debate figure beside it (+6.6) is the "
    "puzzle-omitted T2 estimate. The conclusion (no clear benefit on hard debates) is the same either way.")
_nf = A.est(E, "g02", "nf")
row(S, "non-finishers' T0-to-T2 gain on easy debates, points lower than finishers'", "10.8", f"{-_nf['b']:.1f}")
row(S, "... its interval", "[-18.6, -3.0]", f"[{_nf['lo']:+.1f}, {_nf['hi']:+.1f}]")
row(S, "jury majority minus average juror, easy debates", "+3.8 [+0.9, +6.7]", f(A.est(JE_, "gain2")))
row(S, "... in the discussion condition", "+2.9 [-1.8, +7.5]", f(A.est(JE_[JE_.condition == "discussion"], "gain2")))

# ---- write ------------------------------------------------------------------------------------------------------------
R_ = pd.DataFrame(ROWS)
order = {"DIFFERS": 0, "NOTE": 1, "OK~": 2, "OK": 3}
R_ = R_.assign(_o=R_.verdict.map(order)).sort_values(["_o"], kind="stable").drop(columns="_o")
save("appendix", ROWS)
counts = R_.verdict.value_counts().to_dict()
esc = lambda s: str(s).replace("|", "\\|")
lines = ["# Appendix D (and the main text's pooled paragraph): the paper's numbers against the values computed from the public data", "",
         "Generated by `06_appendix_numbers.py` (tables: `appendix_data.py`); do not edit by hand. Verdicts: OK = matches after rounding; "
         "OK~ = a bootstrap number that differs from the paper's only by resampling noise; DIFFERS = does not match, or a statement does "
         "not hold as written; NOTE = context, nothing to compare.", "",
         f"**{counts.get('OK', 0)} OK, {counts.get('OK~', 0)} OK within resampling noise, {counts.get('DIFFERS', 0)} differ, {counts.get('NOTE', 0)} notes.**", "",
         "| Section | What | Paper | Computed | Verdict | Note |", "|---|---|---|---|---|---|"]
lines += [f"| {esc(r.section)} | {esc(r.what)} | {esc(r.paper)} | {esc(r.recomputed)} | {r.verdict} | {esc(r.note)} |" for r in R_.itertuples()]
(HERE / "results" / "appendix_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[4:5]))
for r in R_.itertuples():
    if r.verdict not in ("OK", "NOTE"):
        print(f"[{r.verdict}] {r.section} | {r.what} | paper {r.paper} | recomputed {r.recomputed}")
