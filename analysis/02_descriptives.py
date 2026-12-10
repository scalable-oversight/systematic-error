#!/usr/bin/env python3
"""Descriptive statistics and bootstrap confidence intervals for both experiments, from the public data.

Covers, for Experiment 1: majority accuracy at T1 and T2, individual vs majority accuracy (all / easy / hard, by
condition), the mean-log-odds rule, the jury-level "surprisingly popular" rule, unanimity, majority-shift scores and
the share of jurors moving toward a wrong initial majority. For Experiment 2: the same majority-shift descriptives.

Bootstrap CIs are 95% percentile intervals from 10,000 resamples of juries within transcript, as the paper's
footnote says. They use this script's own random stream, so a CI bound can differ from the paper's in the last
digit; 05_check_paper.py allows for that.

    python 02_descriptives.py      ->  results/descriptives.json
"""
import numpy as np
import pandas as pd
from scipy import stats

import common as C

N_BOOT = 10_000
SEED = 20261130
COLLECT = None       # when a dict: every bootstrap distribution is also stored here under its key (see ci_seed_ranges)


def keep(key, b):
    if COLLECT is not None:
        COLLECT[key] = b
    return b


def pct(x):
    return float(100 * np.mean(x))


def gain_rows(J, rng):
    """Majority accuracy minus mean member accuracy at T2 (points), juries resampled within transcript."""
    out = {}
    for diff in ("all", "easy", "hard"):
        d0 = J if diff == "all" else J[J["difficulty"] == diff]
        for cond in ["all"] + C.CONDS:
            d = d0 if cond == "all" else d0[d0["condition"] == cond]
            maj, ind = d["maj2"].to_numpy(float), d["indiv2"].to_numpy(float)
            idx = C.strat_boot_indices(d["transcript"], N_BOOT, rng)
            b = keep(f"gain/{diff}/{cond}", 100 * (maj[idx].mean(1) - ind[idx].mean(1)))
            lo, hi = C.pct_ci(b)
            out[f"{diff}/{cond}"] = dict(juries=len(d), individual=pct(ind), majority=pct(maj),
                                         gain=pct(maj) - pct(ind), ci=[lo, hi], ci_excludes_zero=bool(lo > 0 or hi < 0))
    return out


def mean_rule(J, rng):
    """Accuracy of 'mean log-odds > 0' against the majority vote, by condition and timepoint, with a paired
    bootstrap CI for the difference (juries resampled within transcript)."""
    out = {}
    for cond in ["all"] + C.CONDS:
        d = J if cond == "all" else J[J["condition"] == cond]
        idx = C.strat_boot_indices(d["transcript"], N_BOOT, rng)
        for t in (1, 2):
            mr, maj = (d[f"mean_L{t}"] > 0).to_numpy(float), d[f"maj{t}"].to_numpy(float)
            b = 100 * (mr[idx].mean(1) - maj[idx].mean(1))
            lo, hi = C.pct_ci(b)
            # exact McNemar on the juries where the two rules disagree
            n10, n01 = int(((mr == 1) & (maj == 0)).sum()), int(((mr == 0) & (maj == 1)).sum())
            p = float(stats.binomtest(n10, n10 + n01, 0.5).pvalue) if n10 + n01 else 1.0
            out[f"T{t}/{cond}"] = dict(mean_rule=pct(mr), majority=pct(maj), diff=pct(mr) - pct(maj), ci=[lo, hi],
                                       mean_right_majority_wrong=n10, majority_right_mean_wrong=n01, mcnemar_p=p)
    return out


def sp_jury(P, J):
    """'Surprisingly popular' within each jury (as preregistered for Experiment 1): the SP answer is the debater whose actual
    share of the jury's three votes exceeds the mean predicted share for that debater; equal shares -> the majority
    verdict. Predictions are averaged over the jurors who gave one (the T1 question could be left blank)."""
    out = {}
    for t in (1, 2):
        g = P.groupby("jury")
        share = g[f"v{t}"].mean()
        pred = g[f"pred{t}"].mean()                     # NaN-skipping mean
        maj = (share > 0.5).astype(int)
        d = share - pred
        sp = np.where(d.isna() | np.isclose(d, 0, atol=1e-12), maj, (d > 0).astype(int))
        sp = pd.Series(sp, index=share.index)
        differ = sp != maj
        cond = J.set_index("jury")["condition"].reindex(share.index)
        out[f"T{t}"] = dict(
            juries=len(sp), sp_differs_from_majority=int(differ.sum()), pct_differ=pct(differ),
            sp_accuracy=pct(sp), majority_accuracy=pct(maj),
            sp_right_majority_wrong=int(((sp == 1) & (maj == 0)).sum()),
            majority_right_sp_wrong=int(((sp == 0) & (maj == 1)).sum()),
            mcnemar_p=float(stats.binomtest(int(((sp == 1) & (maj == 0)).sum()), int(differ.sum()), 0.5).pvalue),
            by_condition={a: dict(sp=pct(sp[cond == a]), majority=pct(maj[cond == a]), differ=int(differ[cond == a].sum()))
                          for a in C.CONDS},
            missing_predictions=int(P[f"pred{t}"].isna().sum()))
    return out


def shift(P, J, rng):
    """Unanimity, majority-shift score, and the share of jurors moving toward the T1 majority."""
    out = dict(unanimous={}, score={}, toward_wrong={}, toward_right={}, toward_all={})
    boots = {}
    for a in C.CONDS:
        d = J[J["condition"] == a]
        out["unanimous"][a] = dict(n=int(d["unanimous2"].sum()), of=len(d), pct=pct(d["unanimous2"]))
        idx = C.strat_boot_indices(d["transcript"], N_BOOT, rng)
        s = d["shift"].to_numpy(float)
        boots["score", a] = s[idx].mean(1)
        out["score"][a] = dict(mean=float(s.mean()), ci=list(C.pct_ci(boots["score", a])))
        for key, sub in (("toward_wrong", d[d["maj1"] == 0]), ("toward_right", d[d["maj1"] == 1]), ("toward_all", d)):
            n = sub["n_toward"].to_numpy(float)
            idx = C.strat_boot_indices(sub["transcript"], N_BOOT, rng)
            boots[key, a] = 100 * n[idx].sum(1) / (3 * len(sub))
            out[key][a] = dict(juries=len(sub), jurors=3 * len(sub), moved_toward=int(n.sum()),
                               pct=float(100 * n.sum() / (3 * len(sub))), ci=list(C.pct_ci(boots[key, a])))
    for key in ("score", "toward_wrong", "toward_right", "toward_all"):
        for a in ("exposure", "discussion"):
            est = out[key][a]["mean" if key == "score" else "pct"] - out[key]["control"]["mean" if key == "score" else "pct"]
            out[key][f"{a}-control"] = dict(est=float(est), ci=list(C.pct_ci(boots[key, a] - boots[key, "control"])))
    for (key, a), b in list(boots.items()):
        keep(f"{key}/{a}", b)
        if a != "control":
            keep(f"{key}/{a}-control", b - boots[key, "control"])
    # juror moves toward / none / away
    out["moves"] = {a: {k: int(v) for k, v in P[P["condition"] == a]["move"].value_counts().sort_index().items()} for a in C.CONDS}
    return out


def accuracy(P, J):
    out = {}
    for t in (1, 2):
        out[f"majority_T{t}"] = dict(correct=int(J[f"maj{t}"].sum()), of=len(J), pct=pct(J[f"maj{t}"]))
        out[f"individual_T{t}"] = dict(correct=int(P[f"v{t}"].sum()), of=len(P), pct=pct(P[f"v{t}"]))
        out[f"majority_T{t}_by_condition"] = {a: dict(correct=int(J.loc[J["condition"] == a, f"maj{t}"].sum()),
                                                      of=int((J["condition"] == a).sum())) for a in C.CONDS}
    up, down = int(((J["maj1"] == 0) & (J["maj2"] == 1)).sum()), int(((J["maj1"] == 1) & (J["maj2"] == 0)).sum())
    out["majority_T1_to_T2"] = dict(wrong_to_right=up, right_to_wrong=down,
                                    mcnemar_p=float(stats.binomtest(up, up + down, 0.5).pvalue),
                                    by_condition={a: dict(
                                        wrong_to_right=int(((J["maj1"] == 0) & (J["maj2"] == 1) & (J["condition"] == a)).sum()),
                                        right_to_wrong=int(((J["maj1"] == 1) & (J["maj2"] == 0) & (J["condition"] == a)).sum()))
                                        for a in C.CONDS})
    return out


def ci_seed_ranges(P, J, seeds=range(1, 41)):
    """Every bootstrap CI again under 40 other random streams of 10,000 resamples each:
      lo / hi   the [min, max] of each bound over the 40 streams (how far a 10,000-resample bound can move)
      pooled    the CI from all 400,000 resamples together (where the bound settles)
    Jury-level statistics move on a coarse grid (1/3 of a jury), so a bound can jump by a grid step between streams."""
    global COLLECT
    per, allb = {}, {}
    for s in seeds:
        COLLECT = {}
        rng = np.random.default_rng(s)
        shift(P, J, rng), gain_rows(J, rng)
        for k, b in COLLECT.items():
            lo, hi = C.pct_ci(b)
            per.setdefault(k, dict(lo=[], hi=[]))
            per[k]["lo"].append(lo), per[k]["hi"].append(hi)
            allb.setdefault(k, []).append(b)
    COLLECT = None
    return {k: dict(lo=[min(v["lo"]), max(v["lo"])], hi=[min(v["hi"]), max(v["hi"])],
                    pooled=list(C.pct_ci(np.concatenate(allb[k])))) for k, v in per.items()}


def main():
    out = {}
    for exp in C.EXPERIMENTS:
        P, J = C.analysed(exp)
        rng = np.random.default_rng(SEED)
        r = dict(accuracy=accuracy(P, J), shift=shift(P, J, rng))
        r["gain"] = gain_rows(J, rng)
        r["mean_rule"] = mean_rule(J, rng)
        r["sp_jury"] = sp_jury(P, J)
        r["ci_seed_ranges"] = ci_seed_ranges(P, J)
        out[exp] = r
        print(f"== {exp}")
        print(" accuracy:", {k: v for k, v in r["accuracy"].items() if not k.endswith("by_condition")})
        for k in ("unanimous", "score", "toward_wrong"):
            print(f" {k}:", r["shift"][k])
        for k, v in r["gain"].items():
            print(f" gain {k}: ind {v['individual']:.1f} maj {v['majority']:.1f} gain {v['gain']:+.1f} "
                  f"[{v['ci'][0]:+.1f}, {v['ci'][1]:+.1f}]")
        for k, v in r["mean_rule"].items():
            print(f" mean rule {k}: {v['mean_rule']:.1f} vs {v['majority']:.1f}  diff {v['diff']:+.1f} "
                  f"[{v['ci'][0]:+.1f}, {v['ci'][1]:+.1f}]  McNemar p {v['mcnemar_p']:.2f}")
        for k, v in r["sp_jury"].items():
            print(f" SP {k}:", {kk: vv for kk, vv in v.items() if kk != "by_condition"})
    C.save("descriptives", out)


if __name__ == "__main__":
    main()
