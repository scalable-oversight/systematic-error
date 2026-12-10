#!/usr/bin/env python3
"""The non-Bayesian numbers of Appendices A, B and C, from the public data and the input files in inputs/.

Appendix A (Stimuli)
  transcripts     per transcript: turn lengths without reference markers, numbers of definitions, sources and quotes
                  (counted on the debate pages participants saw; identical in both experiments)
  by_transcript   change in jury majority accuracy from T1 to T2 per transcript, control and discussion, both
                  experiments pooled (Figure "fig-combined"), the ranking by discussion minus control, and the
                  discussion juries that flipped from wrong to right
Appendix B (Experiment 1 preregistration)
  exp1_samples    counts quoted in the appendix (easy / hard juries, the H6 readings, slider bounds, AI-use juries)
  h5_difficulty   H5 by difficulty: discordant juries and closed-form binomial Bayes factors
  fig_agg         Figure "fig-agg": individual accuracy, majority verdict and sign of the mean log-odds at T2, by
                  condition and difficulty, and for resampled triads of DC-Debates judges; bootstrap CIs
  sp_pooled       Table "tab:sp": the three rules on votes pooled within transcript, with bootstrap CIs
  sp_jury         "surprisingly popular" within each jury against the jury majority
Appendix C (Experiment 2 preregistration)
  exp2_design     when the stopping rule was met, live screens without a verdict, AI-use juries
  exp2_scores     distribution of the majority-shift score (values taken, share of zeros, SD, share above 0)
  exit_survey     Table "tab:exit2" and the text after it

Definitions follow the two preregistrations.

    python 09_appendix_abc.py      ->  results/appendix_abc.json
"""
import importlib.util
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

import common as C

HERE = Path(__file__).resolve().parent
N_BOOT = 10_000
N_PERM = 100_000
SEED = 20261204
CI_SEEDS = range(1, 11)          # further random streams, to show how far a 10,000-resample bound can move
DC_DEBATES = C.INPUTS / "dc_debates_judgments.csv"
NAMES = {"02": "Bergs 2", "03": "Early Universe Galaxies 1", "06": "Gravitational Lens Modelling 2",
         "07": "Internal Temperature of Stars 1", "10": "Large Linear Structure 2", "11": "Little Red Dots 1",
         "13": "Rust 1", "16": "Database Deletion 2", "18": "ORM Library 2", "19": "Prefix-sum 1",
         "21": "Probability 1", "23": "Switch 1"}
ALL = C.EASY + C.HARD


def _bayes03():
    spec = importlib.util.spec_from_file_location("bayes03", HERE / "03_bayes.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ci(x):
    return [float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def seed_range(f):
    """f(rng) -> {key: bootstrap draws}. Returns {key: dict(lo=[min, max], hi=[min, max])} over CI_SEEDS."""
    per = {}
    for s in CI_SEEDS:
        for k, b in f(np.random.default_rng(s)).items():
            lo, hi = ci(b)
            per.setdefault(k, dict(lo=[], hi=[]))
            per[k]["lo"].append(lo), per[k]["hi"].append(hi)
    return {k: dict(lo=[min(v["lo"]), max(v["lo"])], hi=[min(v["hi"]), max(v["hi"])]) for k, v in per.items()}


# ---------------------------------------------------------------- Appendix A: the transcripts

def transcripts():
    """A turn is everything one debater says in one row of the debate table (an opening claim, or the two claims of
    an argument). Its length is the number of visible characters of its claims, reference markers such as
    "[Quote 1]" left out. Claim lengths and the counts of definitions, sources, quotes and images were taken from the
    debate pages participants saw (inputs/transcript_claims.csv, inputs/transcripts.csv; see inputs/README.md)."""
    claims = pd.read_csv(C.INPUTS / "transcript_claims.csv", encoding="utf-8")
    pages = pd.read_csv(C.INPUTS / "transcripts.csv", encoding="utf-8")
    out = {}
    for p in pages.itertuples(index=False):
        c = claims[claims["transcript"] == p.transcript]
        L = c.groupby(["row", "speaker"])["chars"].sum()
        out[str(p.transcript).zfill(2)] = dict(
            claims=len(c), turns=len(L), longest_turn=int(L.max()), turns_over_300=int((L > 300).sum()),
            definitions=int(p.definitions), sources=int(p.sources), quotes=int(p.quotes),
            definition_images=int(p.definition_images), question_images=int(p.question_images),
            question=p.question, tier=int(p.tier), filename=p.dc_debates_filename)
    return out


def by_transcript(rng):
    """Change in jury majority accuracy T1 -> T2 per transcript, control and discussion, analysed juries of both
    experiments. CI: juries resampled within transcript x condition x experiment, T1 and T2 kept paired."""
    J = pd.concat([C.analysed(e)[1].assign(exp=e) for e in C.EXPERIMENTS], ignore_index=True)
    rows, boots = {}, {}
    for cond in ("control", "discussion"):
        for t in ALL:
            d = J[(J["condition"] == cond) & (J["transcript"] == t)]
            s = np.zeros(N_BOOT)
            for _, g in d.groupby("exp"):
                idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
                s += (g["maj2"].to_numpy(float) - g["maj1"].to_numpy(float))[idx].sum(1)
            boots[cond, t] = s / len(d)
            rows[f"{cond}/{t}"] = dict(juries=len(d), acc_t1=float(d["maj1"].mean()), acc_t2=float(d["maj2"].mean()),
                                       diff=float(d["maj2"].mean() - d["maj1"].mean()), ci=ci(boots[cond, t]),
                                       wrong_to_right=int(((d["maj1"] == 0) & (d["maj2"] == 1)).sum()),
                                       right_to_wrong=int(((d["maj1"] == 1) & (d["maj2"] == 0)).sum()))
        b = np.mean([boots[cond, t] for t in ALL], axis=0)                     # transcript-balanced
        rows[f"{cond}/all"] = dict(juries=int((J["condition"] == cond).sum()),
                                   diff=float(np.mean([rows[f"{cond}/{t}"]["diff"] for t in ALL])), ci=ci(b))
    gap = {t: rows[f"discussion/{t}"]["diff"] - rows[f"control/{t}"]["diff"] for t in ALL}
    order = sorted(ALL, key=lambda t: -round(gap[t], 9))
    gap_ci = {t: ci(boots["discussion", t] - boots["control", t]) for t in ALL}
    # two-sided permutation p for the gap: condition labels shuffled among a transcript's control and discussion
    # juries, within experiment (the paper names no test for "nonsignificant"; this one makes no further assumption)
    perm_p = {}
    prng = np.random.default_rng(SEED + 1)
    for t in ALL:
        d = J[(J["transcript"] == t) & J["condition"].isin(["control", "discussion"])]
        ch = (d["maj2"] - d["maj1"]).to_numpy(float)
        is_d = (d["condition"] == "discussion").to_numpy()
        sums = np.zeros(N_PERM)
        for e in d["exp"].unique():
            m = (d["exp"] == e).to_numpy()
            v, k = ch[m], int(is_d[m].sum())
            o = np.argsort(prng.random((N_PERM, len(v))), axis=1)
            sums += v[o][:, :k].sum(1)
        nd, nc = int(is_d.sum()), int((~is_d).sum())
        sim = sums / nd - (ch.sum() - sums) / nc
        perm_p[t] = float(((np.abs(sim) >= abs(gap[t]) - 1e-12).sum() + 1) / (N_PERM + 1))
    return dict(cells=rows, gap=gap, gap_ci=gap_ci, perm_p=perm_p, ranking=order, ranking_names=[NAMES[t] for t in order],
                juries=len(J)), {f"{c}/{t}": b for (c, t), b in boots.items()}


# ---------------------------------------------------------------- Appendix B

def exp1_samples():
    M, J = C.tables("exp1")
    P, A = C.analysed("exp1")
    T = J[J["three"] & ~J["ai_use"]]
    base = M[~M["solo"] & ~M["ai_use"] & M["c1"].notna() & M["c2"].notna()]
    return dict(
        easy_juries=int((A["difficulty"] == "easy").sum()), hard_juries=int((A["difficulty"] == "hard").sum()),
        by_condition_and_difficulty={f"{d}/{a}": int(((A["difficulty"] == d) & (A["condition"] == a)).sum())
                                     for d in ("easy", "hard") for a in C.CONDS},
        analysed_jurors=len(P), jurors_at_slider_bound_T2=int(P["c2"].isin([1, 99]).sum()),
        ai_use_juries=int((J["three"] & J["ai_use"]).sum()), juries_with_ai_use_kept=int(J["analysed_with_ai"].sum()),
        juries_that_lost_a_member=int(T["lost_member"].sum()),
        juries_with_a_member_who_left_in_part_1=int(T["left_in_p1"].sum()),
        juries_with_missing_member_or_credence=int((T["lost_member"] | T["missing_credence"]).sum()),
        member_left_by_part=M[~M["solo"] & ~M["ai_use"] & M["left"]].assign(
            part=lambda d: np.where(d["ghost"], "ghost", d["left_in"]))["part"].value_counts().to_dict(),
        h6_jurors=dict(paper=int((~base["lost_member"]).sum()), keep_all=len(base),
                       drop_left_p1=int((~base["left_in_p1"]).sum()),
                       drop_any_gap=int((~base["lost_member"] & ~base["missing_credence"]).sum())))


def h5_difficulty():
    B = _bayes03()
    _, J = C.analysed("exp1")
    return {d: B.h5(J[J["difficulty"] == d]) for d in ("easy", "hard")}


def fig_agg(rng):
    """Experiment 1 at T2: share of jurors voting correctly, of juries with a correct majority, and of juries whose
    mean log-odds is above 0, by condition and subset. CI: juries resampled within transcript."""
    P, J = C.analysed("exp1")
    out, boots = {}, {}
    for a in C.CONDS:
        for sub, trs in (("all", ALL), ("easy", C.EASY), ("hard", C.HARD)):
            d = J[(J["condition"] == a) & J["transcript"].isin(trs)]
            vals = dict(individual=d["indiv2"].to_numpy(float), majority=d["maj2"].to_numpy(float),
                        mean_rule=(d["mean_L2"] > 0).to_numpy(float))
            idx = C.strat_boot_indices(d["transcript"], N_BOOT, rng)
            for k, v in vals.items():
                boots[f"{a}/{sub}/{k}"] = v[idx].mean(1)
                out[f"{a}/{sub}/{k}"] = dict(n=len(d), value=float(v.mean()), ci=ci(boots[f"{a}/{sub}/{k}"]))
    return out, boots


def triads(rng):
    """Resampled triads of DC-Debates judges (end-of-debate credence, the same 12 transcripts): three judges drawn
    with replacement from one order, the two orders averaged, transcripts averaged with equal weight; a judge at
    exactly 50% votes either way with probability 1/2. Exact (no simulation) for the point values. CI: judges
    resampled within transcript x order; a resample is a set of weights on the judges, so each triad statistic is a
    polynomial in the weights and is evaluated exactly for every resample.

    The mean rule is given twice. 'mean_rule': a triad whose three log-odds sum to exactly zero (say 70%, 30% and
    50%) is not above zero, so it counts as wrong. 'mean_rule_as_drawn': the comparison as the script that drew
    the paper's figure coded it, L_k > -(L_i + L_j) in floating point, where log(.7/.3) + log(.3/.7) can come out a
    rounding error away from zero on either side, so some of those ties count as right. The two differ by about
    0.002."""
    q = pd.read_csv(DC_DEBATES, encoding="utf-8")
    q["transcript"] = q["debate_id"].map(lambda t: str(int(t)).zfill(2))
    q = q[q["transcript"].isin(ALL)]
    per, boot = {}, {}
    for t, g in q.groupby("transcript"):
        res, bres = [], []
        for _, o in g.groupby("correct_debater"):
            c = o["section_4_credence_in_correct_answer"].to_numpy(float)
            n = len(c)
            vote = np.where(c == 0.5, 0.5, c > 0.5).astype(float)          # probability of a correct vote
            L = np.log(np.clip(c, 0.01, 0.99) / (1 - np.clip(c, 0.01, 0.99)))
            pos = ((L[:, None, None] + L[None, :, None] + L[None, None, :]) > 1e-12).astype(float)
            drawn = (L[None, None, :] > -(L[:, None] + L[None, :])[:, :, None]).astype(float)
            W = rng.multinomial(n, np.full(n, 1 / n), size=N_BOOT) / n     # resampling weights
            w0 = np.full((1, n), 1 / n)

            def stat(W):
                p = W @ vote
                tri = lambda T: np.concatenate([np.einsum("ijk,bi,bj,bk->b", T, w, w, w, optimize=True)
                                                for w in np.array_split(W, max(1, len(W) // 500))])
                return dict(individual=p, majority=p ** 3 + 3 * p ** 2 * (1 - p), mean_rule=tri(pos), mean_rule_as_drawn=tri(drawn))
            res.append({k: float(v[0]) for k, v in stat(w0).items()})
            bres.append(stat(W))
        per[t] = {k: float(np.mean([r[k] for r in res])) for k in res[0]} | dict(judges=len(g))
        boot[t] = {k: np.mean([b[k] for b in bres], axis=0) for k in bres[0]}
    out, boots = {}, {}
    for sub, trs in (("all", ALL), ("easy", C.EASY), ("hard", C.HARD)):
        for k in ("individual", "majority", "mean_rule", "mean_rule_as_drawn"):
            boots[f"triads/{sub}/{k}"] = np.mean([boot[t][k] for t in trs], axis=0)
            out[f"triads/{sub}/{k}"] = dict(n=int(sum(per[t]["judges"] for t in trs)),
                                            value=float(np.mean([per[t][k] for t in trs])), ci=ci(boots[f"triads/{sub}/{k}"]))
    return out, boots


def sp_rules(vote, L, pred):
    """Vectorised over the last axis (participants). Correctness of: the majority (an exact tie scores 1/2); the sign
    of the mean log-odds; 'surprisingly popular' (the correct debater's actual vote share exceeds its mean predicted
    share; equal shares -> the majority verdict). Predictions are averaged over the participants who gave one."""
    share = vote.mean(-1)
    tie = np.isclose(share, 0.5)
    maj = np.where(tie, 0.5, (share > 0.5).astype(float))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        d = share - np.nanmean(pred, axis=-1)
    sp = np.where(np.isnan(d) | np.isclose(d, 0, atol=1e-12), maj, (d > 0).astype(float))
    return dict(majority=maj, mean_rule=(L.mean(-1) > 0).astype(float), sp=sp, tie=tie)


def sp_pools(complete_case=False):
    """T1: every participant with a T1 credence (all conditions, solo participants and members of excluded juries,
    but not AI-use juries). T2: every member of a three-person jury of that condition with a T2 credence."""
    M, _ = C.tables("exp1")
    M = M[~M["ai_use"]]
    pools = {"T1/all": M[M["c1"].notna()].assign(vote=lambda d: d["v1"], L=lambda d: d["L1"], pred=lambda d: d["pred1"])}
    for a in C.CONDS:
        d = M[~M["solo"] & (M["condition"] == a) & M["c2"].notna()]
        pools[f"T2/{a}"] = d.assign(vote=d["v2"], L=d["L2"], pred=d["pred2"])
    if complete_case:
        pools = {k: d[d["pred"].notna()] for k, d in pools.items()}
    return pools


def sp_pooled(rng, complete_case=False):
    out, boots = {}, {}
    for key, d in sp_pools(complete_case).items():
        per, b = {}, {k: np.zeros(N_BOOT) for k in ("majority", "mean_rule", "sp")}
        for t, g in d.groupby("transcript"):
            v, L, p = g["vote"].to_numpy(float), g["L"].to_numpy(float), g["pred"].to_numpy(float)
            r = sp_rules(v, L, p)
            per[t] = dict(n=len(g), majority=float(r["majority"]), mean_rule=float(r["mean_rule"]), sp=float(r["sp"]),
                          tie=bool(r["tie"]), share=float(v.mean()), pred_mean=float(np.nanmean(p)))
            idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
            rb = sp_rules(v[idx], L[idx], p[idx])
            for k in b:
                b[k] += rb[k]
        row = dict(participants=len(d), missing_predictions=int(d["pred"].isna().sum()), per_transcript=per,
                   sp_right_majority_wrong=sum(1 for x in per.values() if x["sp"] == 1 and x["majority"] == 0),
                   majority_right_sp_wrong=sum(1 for x in per.values() if x["majority"] == 1 and x["sp"] == 0),
                   majority_ties=sum(1 for x in per.values() if x["tie"]))
        for k in b:
            row[k] = float(np.mean([x[k] for x in per.values()]))
            row[f"{k}_ci"] = ci(b[k] / len(per))
            boots[f"{key}/{k}"] = b[k] / len(per)
        out[key] = row
    return out, boots


def sp_jury(pooled):
    """SP within each analysed jury against the jury's own majority, split by whether the pooled majority for its
    transcript (T1: everyone; T2: the jury's condition) was correct."""
    P, J = C.analysed("exp1")
    out = {}
    for t in (1, 2):
        rows = []
        for jid, g in P.groupby("jury"):
            r = sp_rules(g[f"v{t}"].to_numpy(float), g[f"L{t}"].to_numpy(float), g[f"pred{t}"].to_numpy(float))
            cond, tr = g["condition"].iloc[0], g["transcript"].iloc[0]
            pm = pooled["T1/all" if t == 1 else f"T2/{cond}"]["per_transcript"][tr]["majority"]
            rows.append(dict(condition=cond, majority=float(r["majority"]), sp=float(r["sp"]), pooled=pm))
        R = pd.DataFrame(rows)
        res = dict(juries=len(R), differ=int((R["sp"] != R["majority"]).sum()), by_condition={})
        for a in C.CONDS:
            for pm, lab in ((0.0, "pooled_wrong"), (1.0, "pooled_right"), (0.5, "pooled_tied"), (None, "all")):
                s = R[(R["condition"] == a) & ((R["pooled"] == pm) if pm is not None else True)]
                if len(s):
                    res["by_condition"][f"{a}/{lab}"] = dict(juries=len(s), sp=float(s["sp"].mean()), majority=float(s["majority"].mean()),
                                                             advantage=float(s["sp"].mean() - s["majority"].mean()))
        out[f"T{t}"] = res
    return out


# ---------------------------------------------------------------- Appendix C

def exp2_design():
    """When the stopping rule was met (the moment the 36th transcript/condition pair reached 8 analysed juries), and
    the live screens without a verdict: people whose live writing-sample screen returned an error, or stayed
    'unknown' although they went on to the jury task. The paper's hours of open recruitment (20.9) were counted
    from Prolific's submission start times, which are not in the public data; only the clock time elapsed since the
    first jury formed can be given here."""
    M, J = C.tables("exp2")
    G = C.people("exp2")
    A = J[J["analysed"]].sort_values("formed")
    count, met = {}, None
    for tr, cond, at in zip(A["transcript"], A["condition"], A["formed"]):
        count[tr, cond] = count.get((tr, cond), 0) + 1
        if len(count) == 36 and min(count.values()) >= 8:
            met = at
            break
    placed_pids = set(M["pid"])
    no_verdict = G[(G["gt_screenVerdict"] == "error") | ((G["gt_screenVerdict"] == "unknown") & G.index.isin(placed_pids))]
    rescored_ai = set(G.index[C.as_bool(G["screen_missed_ai"])])
    placed = M[M["pid"].isin(no_verdict.index)]
    return dict(first_jury_formed_utc=str(J["formed"].min()), target_met_utc=str(met),
                last_jury_formed_utc=str(J["formed"].max()),
                clock_hours_from_first_jury_to_target=(met - J["formed"].min()).total_seconds() / 3600,
                dates_juries_formed=sorted({str(d) for d in J["formed"].dt.date}),
                live_screens_without_verdict=len(no_verdict),
                of_which_placed_in_a_jury=int(placed["pid"].nunique()),
                rescored_ai_and_placed=int(placed[placed["pid"].isin(rescored_ai)]["pid"].nunique()),
                ai_use_juries=int((J["three"] & J["ai_use"]).sum()),
                ai_use_juries_with_a_rescored_member=int(M[M["pid"].isin(rescored_ai) & ~M["solo"]]["jury"].nunique()),
                juries_with_ai_use_kept=int(J["analysed_with_ai"].sum()))


def exp2_scores():
    _, J = C.analysed("exp2")
    out = dict(values_taken=sorted({round(float(x), 6) for x in J["shift"]}), by_condition={})
    for a in C.CONDS:
        s = J.loc[J["condition"] == a, "shift"]
        out["by_condition"][a] = dict(juries=len(s), sd=float(s.std(ddof=1)), share_positive=float((s > 0).mean()),
                                      share_zero=float((s == 0).mean()), share_negative=float((s < 0).mean()))
    return out


def exit_survey():
    """The two exit-survey items of Experiment 2 for the 921 analysed jurors (gt_usability_disc_useful and
    gt_usability_disc_pressure in participants.csv). Answers are '1 - No pressure at all', '2', ... '5 - ...'."""
    g = C.people("exp2")
    P, _ = C.analysed("exp2")
    num = lambda v: np.nan if pd.isna(v) else float(str(v).split(" ")[0])
    P = P.assign(useful=P["pid"].map(g["gt_usability_disc_useful"]).map(num),
                 pressure=P["pid"].map(g["gt_usability_disc_pressure"]).map(num))

    def summ(s):
        s = s.dropna()
        return dict(n=int(len(s)), mean=float(s.mean()), sd=float(s.std(ddof=1)), share_above_1=float((s > 1).mean()),
                    share_4_5=float((s >= 4).mean()))
    out = dict(jurors=len(P), useful={}, pressure={}, pressure_by_move={}, spearman={},
               answers_range=dict(useful=[float(P["useful"].min()), float(P["useful"].max())],
                                  pressure=[float(P["pressure"].min()), float(P["pressure"].max())]))
    for a in C.CONDS:
        d = P[P["condition"] == a]
        out["useful"][a] = summ(d["useful"]) if d["useful"].notna().any() else None
        out["pressure"][a] = summ(d["pressure"])
        out["pressure_by_move"][a] = {lab: summ(d.loc[d["move"] == k, "pressure"])
                                      for k, lab in ((1, "toward"), (0, "unchanged"), (-1, "away"))}
        x = d[["pressure", "move"]].dropna()
        out["spearman"][a] = float(stats.spearmanr(x["pressure"], x["move"]).statistic)
    return out


def main():
    rng = np.random.default_rng(SEED)
    R = dict(transcripts=transcripts())
    R["by_transcript"], b1 = by_transcript(rng)
    R["exp1_samples"] = exp1_samples()
    R["h5_difficulty"] = h5_difficulty()
    R["fig_agg"], b2 = fig_agg(rng)
    tri, b3 = triads(rng)
    R["fig_agg"].update(tri)
    R["sp_pooled"], b4 = sp_pooled(rng)
    R["sp_pooled_complete_case"], _ = sp_pooled(rng, complete_case=True)
    R["sp_jury"] = sp_jury(R["sp_pooled"])
    R["exp2_design"] = exp2_design()
    R["exp2_scores"] = exp2_scores()
    R["exit_survey"] = exit_survey()
    # how far each bootstrap bound moves between random streams
    global CI_SEEDS
    R["ci_seed_ranges"] = dict(by_transcript=seed_range(lambda r: by_transcript(r)[1]),
                               fig_agg=seed_range(lambda r: fig_agg(r)[1]),
                               sp_pooled=seed_range(lambda r: sp_pooled(r)[1]))
    CI_SEEDS = range(1, 9)                           # the triads' bootstrap is slower: eight further streams
    R["ci_seed_ranges"]["fig_agg"].update(seed_range(lambda r: triads(r)[1]))
    C.save("appendix_abc", R)

    T = R["transcripts"]
    print("transcripts:", {t: (v["longest_turn"], v["definitions"], v["sources"]) for t, v in T.items()})
    print("ranking (discussion minus control):", R["by_transcript"]["ranking_names"])
    print("exp1 samples:", R["exp1_samples"])
    for d, v in R["h5_difficulty"].items():
        print(f"h5 {d}:", {a: (x["improving"], x["discordant"], round(x["bf_plus"], 2), round(x["bf_minus"], 2), round(x["bf01"], 2)) for a, x in v.items()})
    for k, v in R["sp_pooled"].items():
        print(f"SP pooled {k}: n {v['participants']}", {r: (round(v[r], 2), [round(x, 2) for x in v[r + '_ci']]) for r in ("majority", "mean_rule", "sp")},
              v["sp_right_majority_wrong"], v["majority_right_sp_wrong"], "ties", v["majority_ties"])
    print("SP jury:", {t: (v["juries"], v["differ"]) for t, v in R["sp_jury"].items()})
    print("exp2 design:", R["exp2_design"])
    print("exp2 scores:", R["exp2_scores"])
    print("exit survey:", json.dumps(R["exit_survey"], indent=1)[:1500])


if __name__ == "__main__":
    main()
