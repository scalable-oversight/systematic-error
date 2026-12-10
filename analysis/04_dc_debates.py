#!/usr/bin/env python3
"""Numbers that come from the DC-Debates data (Recchia et al., 2026): inputs/dc_debates_judgments.csv and
inputs/dc_debates_tiers.csv, both taken from that study's public release (see inputs/README.md).

  - the 12 transcripts used here: domain, question and difficulty tier (easy = tiers 1-2, hard = tiers 3-4)
  - the accuracy expected of a majority vote among 3 independent judges of the same 12 transcripts (the paper's
    57.9% "expected from resampled groups of 3 independent judges")
  - individual accuracy on those transcripts (the introduction's "greater than 50% error rate" on hard items)

Resampled juries: three judges drawn with replacement from the judges of one transcript in one order (A or B
honest); the two orders are averaged, then the 12 transcripts with equal weight. Drawing with replacement makes
the three votes independent with the pool's accuracy p, so the expected majority accuracy is exactly
p^3 + 3 p^2 (1 - p): no simulation is needed. A judge who ended at exactly 50% (the earlier study's scale allowed
it) is treated as voting either way with probability 1/2.

    python 04_dc_debates.py      ->  results/dc_debates.json
"""
import numpy as np
import pandas as pd

import common as C

DATA = C.INPUTS / "dc_debates_judgments.csv"
TIERS = C.INPUTS / "dc_debates_tiers.csv"
CRED = "section_4_credence_in_correct_answer"      # end-of-debate credence in the correct answer (0-1)


def tiers():
    """transcript -> (question, domain, difficulty tier), as derived in Recchia et al. (2026)."""
    t = pd.read_csv(TIERS, encoding="utf-8")
    return {int(r.transcript): dict(question=r.question, domain=r.domain, tier=int(r.tier)) for r in t.itertuples()}


def maj3(p):
    return p ** 3 + 3 * p ** 2 * (1 - p)


def triads(q, per_order=True, drop_50=False):
    rows = {}
    for t, g in q.groupby("transcript"):
        res = []
        for _, o in (g.groupby("correct_debater") if per_order else [(None, g)]):
            c = o[CRED].to_numpy(float)
            if drop_50:
                c = c[c != 0.5]
            p = np.where(c == 0.5, 0.5, c > 0.5).mean()        # probability that a drawn judge votes correctly
            L = np.log(np.clip(c, 0.01, 0.99) / (1 - np.clip(c, 0.01, 0.99)))
            # mean-log-odds rule over all ordered triples, exactly (the pool is small enough to enumerate sums)
            s = L[:, None, None] + L[None, :, None] + L[None, None, :]
            res.append(dict(individual=p, majority=maj3(p), mean_rule=float((s > 1e-12).mean())))
        rows[t] = {k: float(np.mean([r[k] for r in res])) for k in res[0]} | dict(judges=len(g))
    overall = {k: float(np.mean([r[k] for r in rows.values()])) for k in ("individual", "majority", "mean_rule")}
    return overall, rows


def main():
    q = pd.read_csv(DATA, encoding="utf-8")
    q["transcript"] = q["debate_id"].map(lambda t: str(int(t)).zfill(2))
    used = q[q["transcript"].isin(C.EASY + C.HARD)].copy()
    T = tiers()
    info = {t: T[int(t)] for t in C.EASY + C.HARD}
    out = dict(
        judges_all_24=len(q), judges_of_the_12=len(used), judges_at_50=int((used[CRED] == 0.5).sum()),
        transcripts=info,
        domains={d: sum(1 for v in info.values() if v["domain"] == d) for d in ("astrophysics", "brainteasers", "coding")},
        distinct_questions=len({v["question"] for v in info.values()}),
        easy_all_tier_1_2=all(info[t]["tier"] in (1, 2) for t in C.EASY),
        hard_all_tier_3_4=all(info[t]["tier"] in (3, 4) for t in C.HARD),
    )
    overall, per = triads(used)
    out["resampled_triads"] = dict(overall=overall, per_transcript=per)
    out["variants"] = dict(
        orders_pooled=triads(used, per_order=False)[0],
        judges_at_50_dropped=triads(used, drop_50=True)[0])
    # individual accuracy by transcript in the earlier study, all 24 (50% counted as half)
    q["acc"] = np.where(q[CRED] == 0.5, 0.5, q[CRED] > 0.5)
    by = q.groupby("debate_id")["acc"].mean()
    out["individual_accuracy_by_transcript_all_24"] = {int(k): float(v) for k, v in by.items()}
    out["transcripts_below_50_all_24"] = sorted(int(k) for k, v in by.items() if v < 0.5)
    out["tiers_of_those"] = {int(k): T[int(k)]["tier"] for k in out["transcripts_below_50_all_24"]}
    C.save("dc_debates", out)
    print("domains", out["domains"], "| distinct questions", out["distinct_questions"],
          "| easy = tiers 1-2:", out["easy_all_tier_1_2"], "| hard = tiers 3-4:", out["hard_all_tier_3_4"])
    print("resampled triads (per order, 50% = coin flip):", {k: round(100 * v, 2) for k, v in overall.items()})
    for k, v in out["variants"].items():
        print(f"  variant {k}:", {kk: round(100 * vv, 2) for kk, vv in v.items()})
    for t in C.EASY + C.HARD:
        print(f"  {t} tier {info[t]['tier']} {info[t]['domain']:<12} judges {per[t]['judges']}  individual "
              f"{100 * per[t]['individual']:.1f}  majority of 3 {100 * per[t]['majority']:.1f}")
    print("transcripts (of 24) with individual accuracy below 50%:", out["tiers_of_those"])


if __name__ == "__main__":
    main()
