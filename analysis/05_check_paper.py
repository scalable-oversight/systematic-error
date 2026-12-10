#!/usr/bin/env python3
"""Compare the numbers in the main text of the paper (abstract to General Discussion) with the values computed from
the public data by scripts 01-04 and fig_shift.py, and write results/report.md.

The appendices are checked by 10_check_appendices.py (A-C) and 06_appendix_numbers.py (D); the sentences of the main
text that pool both experiments (end of Experiment 2 Results, and the abstract's 26%) are checked by 06 as well,
because they repeat Appendix D. Verdicts are explained in checks.py.

Study settings that are not data (payments, Prolific's eligibility filters, the length of each part of the task) are
described in ../data/DOCUMENTATION.md and are not checked here.

    python 05_check_paper.py      ->  results/report.md, results/report_rows.json
"""
import re

import common as C
from checks import check, check_mc, check_true, load, note, write_report


def main():
    S, D, B, Q = load("samples"), load("descriptives"), load("bayes"), load("dc_debates")
    s1, s2, d1, d2 = S["exp1"], S["exp2"], D["exp1"], D["exp2"]

    # ------------------------------------------------------------------ Abstract
    sec = "Abstract"
    check(sec, "three-person juries in Experiment 1", "297", s1["analysed_juries"])
    check(sec, "debate transcripts", "12", s1["transcripts"])
    b2 = B["shift2"]["main"]["contrasts"]
    check_true(sec, "replication Bayes factors between 1 and 3 in both conditions", "1-3",
               1 < b2["H1"]["bf"] < 3 and 1 < b2["H2"]["bf"] < 3, f"{b2['H1']['bf']:.2f} and {b2['H2']['bf']:.2f}")

    # ------------------------------------------------------------------ General Method
    sec = "General Method"
    six = {"United Kingdom", "United States", "Canada", "Australia", "Ireland", "New Zealand"}
    countries = {k: s1["analysed_jurors_background"]["country"].get(k, 0) + s2["analysed_jurors_background"]["country"].get(k, 0)
                 for k in set(s1["analysed_jurors_background"]["country"]) | set(s2["analysed_jurors_background"]["country"])}
    other = {k: v for k, v in countries.items() if k not in six}
    check_true(sec, "six countries of residence", "UK, US, Canada, Australia, Ireland, NZ", set(other) <= {"Unclear", "NA"},
               f"{sum(v for k, v in countries.items() if k in six):,} analysed jurors gave one of the six countries",
               f"Typed answers (gt_country); {sum(other.values())} could not be read as a country or were 'NA'." if other else "Typed answers (gt_country).")
    labels = set(s1["screen"]["ai_screen_outs_by_pangram_label"]) | set(s2["screen"]["ai_screen_outs_by_pangram_label"])
    check_true(sec, "screened out if classified as AI-authored or of mixed human/AI authorship", "AI or mixed", labels <= {"AI", "Mixed"},
               f"detector labels of the people screened out on their writing sample: {s1['screen']['ai_screen_outs_by_pangram_label']} (Exp 1), "
               f"{s2['screen']['ai_screen_outs_by_pangram_label']} (Exp 2)",
               tex="classified as AI-authored, or of mixed human/AI authorship")
    check_true(sec, "screened out if fewer than 11 words", "fewer than 11",
               max(s1["screen"]["short_screen_out_max_words"], s2["screen"]["short_screen_out_max_words"]) < 11
               <= min(s1["screen"]["passed_min_words"], s2["screen"]["passed_min_words"]),
               f"longest text screened out as too short: {s1['screen']['short_screen_out_max_words']:.0f} (Exp 1) and "
               f"{s2['screen']['short_screen_out_max_words']:.0f} (Exp 2) words; shortest text that passed: "
               f"{s1['screen']['passed_min_words']:.0f} and {s2['screen']['passed_min_words']:.0f} words",
               "Consistent with the rule; the rule itself is a study setting.", tex="or which were fewer than 11 words")
    check(sec, "transcripts", "12", len(Q["transcripts"]))
    check_true(sec, "three domains", "3", set(Q["domains"].values()) == {4}, f"{Q['domains']}")
    check_true(sec, "each transcript on a different question", "different", Q["distinct_questions"] == 12, f"{Q['distinct_questions']} distinct questions")
    check(sec, "transcript/condition pairs", "36", s1["transcript_condition_pairs"])
    check(sec, "at least N usable juries per pair (Exp 1 / Exp 2 minimum)", "8", min(s1["per_pair_min"], s2["per_pair_min"]))
    v1, v2 = s1["video_all_people"], s2["video_all_people"]
    check(sec, "participants unable to view the video (%)", "2", 100 * (v1["unable"] + v2["unable"]) / (v1["answered"] + v2["answered"]),
          f"Of everyone who reached the instructions page, both experiments: {v1['unable']}/{v1['answered']} (Exp 1), {v2['unable']}/{v2['answered']} (Exp 2).")
    check(sec, "slider minimum (%)", "1", min(s1["credence_min"], s2["credence_min"]))
    check(sec, "slider maximum (%)", "99", max(s1["credence_max"], s2["credence_max"]))
    check(sec, "T1/T2 credences recorded at exactly 50%", "0", s1["credences_at_50"] + s2["credences_at_50"],
          "The slider excluded 50% at T1 and T2: none is recorded in either experiment.", tex="the slider excluded 50\\% as a possible response")
    note(sec, "majority-shift score: +1 / -1 / 0 per juror, averaged over the jury", "+1, -1, 0", "'move' and 'shift' in common.py",
         "Definition, as coded in common.analysed().", tex=["assigned a score of +1 if", "-1 if it was lower", "and 0 if unchanged"])
    note(sec, "a vote = credence above 50%", "50%", "v1, v2 in common.py", "Definition, as coded in common.tables().",
         tex="assigned greater than 50\\% credence to")

    # ------------------------------------------------------------------ Experiment 1: sample
    sec = "Exp 1 sample"
    check_true(sec, "data collected between 21 and 26 October 2026", "21-26 Oct",
               s1["first_jury_formed_utc"][:10] == "2026-10-21" and s1["last_jury_formed_utc"][:10] == "2026-10-26",
               f"first jury formed {s1['first_jury_formed_utc'][:16]}, last jury formed {s1['last_jury_formed_utc'][:16]} UTC")
    check(sec, "sessions", "3", len(s1["juries_formed_by_date"]), "Days on which juries formed: " + str(s1["juries_formed_by_date"]))
    check(sec, "participants in three-person juries", "1,004", s1["participants_in_three_person_juries"],
          "335 x 3 = 1,005 memberships; one person was counted in two juries (a duplicate browser session), hence 1,004.")
    check(sec, "three-person juries formed", "335", s1["three_person_juries"])
    check(sec, "solo participants", "9", s1["solo_participants"])
    check(sec, "juries excluded: a juror abandoned or never began", "28", s1["excl_lost_member_and_missing_credence"])
    check(sec, "juries excluded: a credence missing at T1 or T2", "5", s1["excl_all_stayed_but_missing_credence"])
    check(sec, "juries excluded: AI-screening re-entry", "5", s1["excl_ai_use"])
    check(sec, "final sample, juries", "297", s1["analysed_juries"])
    check(sec, "final sample, jurors", "891", s1["analysed_jurors"])
    for a, p in zip(C.CONDS, ("98", "96", "103")):
        check(sec, f"{a} juries", p, s1["analysed_by_condition"][a])
    check(sec, "fewest juries per transcript/condition pair", "8", s1["per_pair_min"])
    check(sec, "most juries per transcript/condition pair", "11", s1["per_pair_max"])
    check(sec, "extra jurors in the H6 analysis", "10", s1["h6_jurors_outside_analysed_juries"],
          f"From {s1['h6_juries_outside_analysed']} juries; H6 uses {s1['h6_jurors']} jurors.")
    check(sec, "mean minutes, non-excluded participants", "60.1", s1["duration_minutes_analysed_jurors"]["prolific_time_taken"]["mean"],
          f"Prolific's 'Time taken' for the 891 analysed jurors. The survey programme's own clock gives {s1['duration_minutes_analysed_jurors']['survey_minutes_spent']['mean']:.1f}.")

    # ------------------------------------------------------------------ Table 1
    sec = "Table 1"
    lin, sens = B["lin"]["contrasts"], B["lin_sens"]
    seeds = {h: [sens[f"seed_{s}"]["contrasts"][h] for s in (1, 2, 3, 4)] for h in ("H1", "H2", "H3")}
    for h, (est, lo, hi, bf) in dict(H1=("-0.01", "-0.15", "0.14", "0.17"), H2=("-0.05", "-0.19", "0.10", "0.11"),
                                     H3=("0.04", "-0.10", "0.19", "0.31")).items():
        c = lin[h]
        rng = lambda f: (min(f(x) for x in seeds[h]), max(f(x) for x in seeds[h]))
        check_mc(sec, f"{h} estimate", est, c["median"], *rng(lambda x: x["median"]))
        check_mc(sec, f"{h} HDI lower", lo, c["hdi"][0], *rng(lambda x: x["hdi"][0]))
        check_mc(sec, f"{h} HDI upper", hi, c["hdi"][1], *rng(lambda x: x["hdi"][1]))
        check_mc(sec, f"{h} BF+0", bf, c["bf"], *rng(lambda x: x["bf"]))
    for h, key, (est, lo, hi, bf) in (("H4", "h4", ("-0.47", "-1.30", "0.35", "0.20")), ("H6", "h6", ("-0.28", "-0.87", "0.30", "0.16"))):
        c = B[key]["contrasts"]["H1"]
        acc = "" if B[key]["accepted"] else "FIT NOT ACCEPTED. "
        step = B[key]["ladder"][-1]["step"]
        seeds_ = [x["contrasts"]["H1"]["median"] for x in B.get(f"{key}_seeds", {}).values()]
        check_mc(sec, f"{h} estimate", est, c["median"], *((min(seeds_), max(seeds_)) if seeds_ else (None, None)),
                 comment=acc + ("Fit accepted with the preregistered default sampler settings." if step == 0 else
                                f"The default sampler settings failed the preregistered diagnostics; accepted at ladder step {step + 1} (higher target_accept, longer warmup)."))
        more = [x["contrasts"]["H1"] for x in B.get(f"{key}_seeds", {}).values()]      # H6: four more seeds
        rg = lambda f_: (min(f_(x) for x in more), max(f_(x) for x in more)) if more else (None, None)
        check_mc(sec, f"{h} HDI lower", lo, c["hdi"][0], *rg(lambda x: x["hdi"][0]))
        check_mc(sec, f"{h} HDI upper", hi, c["hdi"][1], *rg(lambda x: x["hdi"][1]))
        check_mc(sec, f"{h} BF+0", bf, c["bf"], *rg(lambda x: x["bf"]))
    h5 = B["h5"]["discussion"]
    check(sec, "H5 estimate", "0.45", h5["theta_median"],
          f"{h5['improving']} of {h5['discordant']} discussion juries that changed verdict improved. Posterior median and HDI of that proportion "
          "under a uniform(0, 1) prior. It is a proportion (null value 0.5); the other rows are log-odds differences (null value 0).")
    check(sec, "H5 HDI lower", "0.18", h5["theta_hdi"][0])
    check(sec, "H5 HDI upper", "0.73", h5["theta_hdi"][1])
    check(sec, "H5 BF+0", "0.31", h5["bf_plus"])
    pdir = dict(H1=lin["H1"]["p_pos"], H2=lin["H2"]["p_pos"], H3=lin["H3"]["p_pos"], H4=B["h4"]["contrasts"]["H1"]["p_pos"],
                H5=h5["p_theta_gt_half"], H6=B["h6"]["contrasts"]["H1"]["p_pos"])
    for h, p in dict(H1=".46", H2=".25", H3=".72", H4=".13", H5=".38", H6=".17").items():
        if h == "H5":
            check(sec, "H5 P_dir", "0" + p, pdir[h], "P(theta > .5) under the uniform(0, 1) prior; exact.")
        else:
            rg = [x["p_pos"] for x in seeds[h]] if h in seeds else []
            check_mc(sec, f"{h} P_dir", "0" + p, pdir[h], *((min(rg), max(rg)) if rg else (None, None)))
    table_bfs = [lin["H1"]["bf"], lin["H2"]["bf"], lin["H3"]["bf"], B["h4"]["contrasts"]["H1"]["bf"], h5["bf_plus"], B["h6"]["contrasts"]["H1"]["bf"]]
    check_true(sec, "caption: all Bayes factors below one", "< 1", max(table_bfs) < 1, f"largest {max(table_bfs):.2f}")

    # ------------------------------------------------------------------ Preregistered analyses text
    sec = "Exp 1 preregistered text"
    note(sec, "contrast priors", "normal(0, 0.4); normal(0, 1); uniform(.5, 1)", "as preregistered",
         "Model specification: fitted here with exactly these priors (03_bayes.py).")
    check_mc(sec, "smallest BF+0 in Table 1", "0.11", min(table_bfs), min(x["bf"] for x in seeds["H2"]), max(x["bf"] for x in seeds["H2"]),
             comment="H2.")
    check_mc(sec, "largest BF+0 in Table 1", "0.31", max(table_bfs), 0.31, 0.33, comment="H3 (linear model) and H5 (exact, 0.31).")
    sens_bfs = [sens[k]["contrasts"][h]["bf"] for k in ("prior_0.2", "prior_0.8") for h in ("H1", "H2", "H3")] + \
               [B["beta"]["contrasts"][h]["bf"] for h in ("H1", "H2", "H3")] + [x["bf"] for h in seeds for x in seeds[h]]
    check_true(sec, "sensitivity analyses also give no BF above 1", "< 1", max(sens_bfs) < 1 and B["beta"]["accepted"],
               f"largest {max(sens_bfs):.2f}", "Contrast prior halved and doubled, five seeds, Beta mixed model.")
    h5c = B["h5"]["control"]
    t5 = "Of the 9 discussion juries whose verdict changed, 4 changed from incorrect to correct (BF$_{-0}$ = 0.51)"
    check(sec, "H5: discussion juries whose verdict changed", "9", h5["discordant"], tex=t5)
    check(sec, "H5: of those, incorrect to correct", "4", h5["improving"], tex=t5)
    check(sec, "H5: BF-0 (discussion)", "0.51", h5["bf_minus"], "Closed form (binomial).", tex=t5)
    t5 = "12 of 19 changed juries improved (BF$_{01}$ = 1.92)"
    check(sec, "H5 control: juries that improved", "12", h5c["improving"], tex=t5)
    check(sec, "H5 control: juries whose verdict changed", "19", h5c["discordant"], tex=t5)
    check(sec, "H5 control: BF01", "1.92", h5c["bf01"], "Closed form (binomial).", tex=t5)

    # ------------------------------------------------------------------ Exploratory analyses, paragraph 1
    sec = "Exp 1 exploratory (1)"
    dif = B["difficulty"]
    worst = max(abs(dif[d]["contrasts"][h]["median"]) for d in ("easy", "hard") for h in ("H1", "H2", "H3"))
    check_true(sec, "easy/hard split shows no condition effect in either", "no effect",
               all(dif[d]["contrasts"][h]["hdi"][0] < 0 < dif[d]["contrasts"][h]["hdi"][1] and dif[d]["contrasts"][h]["bf"] < 1
                   for d in ("easy", "hard") for h in ("H1", "H2", "H3")),
               f"all six 95% HDIs include 0, all BF+0 < 1 (largest absolute estimate {worst:.2f})")
    check_true(sec, "easy = difficulty tiers 1 and 2, hard = tiers 3 and 4", "tiers 1-2; 3-4", Q["easy_all_tier_1_2"] and Q["hard_all_tier_3_4"],
               "the six easy transcripts are all tier 1 or 2, the six hard ones all tier 3 or 4 (DC-Debates tier log)",
               tex=["difficulty tiers 1 and 2", "difficulty tiers 3 and 4"])
    a = d1["accuracy"]
    check(sec, "jury majority accuracy at T2 (%)", "57.9", a["majority_T2"]["pct"], f"{a['majority_T2']['correct']}/{a['majority_T2']['of']}")
    check(sec, "expected accuracy of 3 independent DC-Debates judges (%)", "57.9", 100 * Q["resampled_triads"]["overall"]["majority"],
          "Exact expectation for three judges drawn with replacement, per order then per transcript, a 50% judge counted as a coin flip. "
          f"Variants: orders pooled {100 * Q['variants']['orders_pooled']['majority']:.1f}; 50% judges dropped {100 * Q['variants']['judges_at_50_dropped']['majority']:.1f}.",
          tex="matching the 57.9\\% expected from resampled groups of 3 independent judges")
    mr = d1["mean_rule"]
    signs = {k: v["diff"] for k, v in mr.items() if "/all" not in k}
    check_true(sec, "mean-log-odds rule: no consistent or significant advantage over majority", "none",
               min(signs.values()) < 0 < max(signs.values()) and all(v["ci"][0] <= 0 <= v["ci"][1] for v in mr.values()),
               f"differences {min(signs.values()):+.1f} to {max(signs.values()):+.1f} points by condition and timepoint; every 95% CI includes 0")
    sp = d1["sp_jury"]["T2"]
    t25 = "(25 of 297, or 8\\%, at timepoint 2)"
    check(sec, "juries where SP and majority differ at T2", "25", sp["sp_differs_from_majority"], tex=t25)
    check(sec, "... of how many juries", "297", sp["juries"], tex=t25)
    check(sec, "... as a percentage of 297", "8", sp["pct_differ"], tex=t25)
    check(sec, "SP accuracy at T2 (%)", "58.2", sp["sp_accuracy"])
    check(sec, "majority accuracy at T2 (%)", "57.9", sp["majority_accuracy"])

    # ------------------------------------------------------------------ Exploratory analyses, paragraph 2
    sec = "Exp 1 exploratory (2)"
    g, sr = d1["gain"], d1["ci_seed_ranges"]

    def gain(key, label, ind, maj, diff, lo, hi):
        v, r = g[key], sr[f"gain/{key}"]
        if ind is not None:
            check(sec, f"{label}: individual accuracy (%)", ind, v["individual"])
            check(sec, f"{label}: majority accuracy (%)", maj, v["majority"])
        check(sec, f"{label}: difference (points)", diff, v["gain"])
        check_mc(sec, f"{label}: CI lower", lo, v["ci"][0], *r["lo"], comment=f"400,000-resample bound {r['pooled'][0]:+.1f}")
        check_mc(sec, f"{label}: CI upper", hi, v["ci"][1], *r["hi"], comment=f"400,000-resample bound {r['pooled'][1]:+.1f}")
    gain("all/all", "all transcripts", "55.9", "57.9", "2", "-0.9", "+4.9")
    gain("easy/all", "easy", "62.9", "69.3", "+6.4", "+2.7", "+10.4")
    gain("hard/all", "hard", "48.8", "46.3", "-2.5", "-6.8", "+1.6")
    gain("easy/control", "easy, control", None, None, "+15.0", "+8.2", "+21.8")
    gain("hard/control", "hard, control", None, None, "-10.2", "-17.0", "-3.4")
    others = [f"{d}/{c}" for d in ("easy", "hard") for c in ("exposure", "discussion")]
    check_true(sec, "exposure and discussion CIs always contain zero", "contain 0",
               all(sr[f"gain/{k}"]["pooled"][0] < 0 < sr[f"gain/{k}"]["pooled"][1] for k in others),
               "; ".join(f"{k} [{sr[f'gain/{k}']['pooled'][0]:+.1f}, {sr[f'gain/{k}']['pooled'][1]:+.1f}]" for k in others))
    check(sec, "bootstrap resamples (footnote)", "10,000", 10000, "Juries resampled within transcript, as the footnote says.")

    # ------------------------------------------------------------------ Exploratory analyses, paragraph 3
    sec = "Exp 1 exploratory (3)"
    sh = d1["shift"]
    for a_, p in (("exposure", "46"), ("discussion", "45"), ("control", "23")):
        check(sec, f"unanimous at T2, {a_} (%)", p, sh["unanimous"][a_]["pct"], f"{sh['unanimous'][a_]['n']}/{sh['unanimous'][a_]['of']}")
    for a_, p in (("control", "-0.003"), ("exposure", "0.24"), ("discussion", "0.31")):
        check(sec, f"mean majority-shift score, {a_}", p, sh["score"][a_]["mean"])
    m = B["shift1"]["all"]["contrasts"]
    ms = B["shift1"]["all_seeds"]
    rng = lambda h, f: (min(f(x[h]) for x in ms.values()), max(f(x[h]) for x in ms.values()))
    for h, lab, (est, lo, hi) in (("H1", "discussion - control", ("+0.29", "+0.18", "+0.41")), ("H2", "exposure - control", ("+0.23", "+0.11", "+0.34"))):
        check_mc(sec, f"{lab}: model estimate", est, m[h]["median"], *rng(h, lambda x: x["median"]))
        check_mc(sec, f"{lab}: HDI lower", lo, m[h]["hdi"][0], *rng(h, lambda x: x["hdi"][0]))
        check_mc(sec, f"{lab}: HDI upper", hi, m[h]["hdi"][1], *rng(h, lambda x: x["hdi"][1]))
        lo_bf = min([m[h]["bf"], m[h]["bf_kde"]] + [x[h][k] for x in ms.values() for k in ("bf", "bf_kde")])
        check_true(sec, f"{lab}: BF+0 > 100", "> 100", lo_bf > 100, f"smallest over 5 seeds and both density estimators: {lo_bf:,.0f}")
    check(sec, "majority correct at T1 (%)", "55.6", a["majority_T1"]["pct"], f"{a['majority_T1']['correct']}/{a['majority_T1']['of']}")
    check(sec, "majority correct at T2 (%)", "57.9", a["majority_T2"]["pct"])
    t12 = a["majority_T1_to_T2"]
    check_true(sec, "T1 to T2 accuracy change is nonsignificant", "n.s.", t12["mcnemar_p"] > 0.05,
               f"{t12['wrong_to_right']} juries wrong->right, {t12['right_to_wrong']} right->wrong; exact McNemar p = {t12['mcnemar_p']:.2f}")
    for a_, p in (("discussion", "39"), ("exposure", "35"), ("control", "23")):
        v = sh["toward_wrong"][a_]
        check(sec, f"jurors moving toward a wrong T1 majority, {a_} (%)", p, v["pct"], f"{v['moved_toward']}/{v['jurors']} jurors in {v['juries']} juries")
    w, ws = B["shift1"]["wrong"]["contrasts"], B["shift1"]["wrong_seeds"]
    for h, lab, p in (("H1", "discussion", "29.4"), ("H2", "exposure", "8.6")):
        vals = [x[h]["bf"] for x in ws.values()]
        check_mc(sec, f"{lab} BF+0, juries wrong at T1", p, w[h]["bf"], min(vals), max(vals),
                 comment=f"Model on the {B['shift1']['wrong']['juries']} juries whose T1 majority was wrong (outcome: the majority-shift score, "
                         f"not the percentage of jurors quoted beside it). ArviZ-KDE check: {w[h]['bf_kde']:.1f}.")

    # ------------------------------------------------------------------ Experiment 2: sample
    sec = "Exp 2 sample"
    check(sec, "participants in three-person juries", "1,053", s2["participants_in_three_person_juries"])
    check(sec, "three-person juries formed", "351", s2["three_person_juries"])
    check(sec, "solo participants", "19", s2["solo_participants"])
    check(sec, "juries excluded: task not completed or credence missing", "40", s2["excl_missing_credence_total"],
          f"All 40 have a credence missing at T1 or T2 ({s2['excl_lost_member_and_missing_credence']} lost a member, "
          f"{s2['excl_all_stayed_but_missing_credence']} did not). {s2['lost_member_but_credences_complete']} further juries had a member who gave "
          "both credences but never reached the end of the task page; they are in the analysed sample, as the prereg's rule (credences) implies.")
    check(sec, "juries excluded: AI writing sample missed by the live scorer", "4", s2["excl_ai_use"], ", ".join(s2["ai_use_juries"]))
    check(sec, "final sample, juries", "307", s2["analysed_juries"])
    check(sec, "final sample, jurors", "921", s2["analysed_jurors"])
    for a_, p in zip(C.CONDS, ("106", "100", "101")):
        check(sec, f"{a_} juries", p, s2["analysed_by_condition"][a_])
    check(sec, "fewest juries per pair", "8", s2["per_pair_min"])
    check(sec, "most juries per pair", "11", s2["per_pair_max"])
    dur = s2["duration_minutes_analysed_jurors"]
    check(sec, "mean minutes, non-excluded participants", "62.2", dur["prolific_time_taken"]["mean"],
          f"Prolific's 'Time taken', available for {dur['prolific_time_taken']['n']} of the 921 analysed jurors. "
          f"The survey programme's own clock gives {dur['survey_minutes_spent']['mean']:.1f}.")

    # ------------------------------------------------------------------ Experiment 2: results
    sec = "Exp 2 results"
    sh2, r2 = d2["shift"], d2["ci_seed_ranges"]
    for a_, p in (("exposure", "33"), ("discussion", "44"), ("control", "33")):
        check(sec, f"unanimous at T2, {a_} (%)", p, sh2["unanimous"][a_]["pct"], f"{sh2['unanimous'][a_]['n']}/{sh2['unanimous'][a_]['of']}")
    for a_, p in (("control", "0.08"), ("exposure", "0.17"), ("discussion", "0.20")):
        check(sec, f"mean majority-shift score, {a_}", p, sh2["score"][a_]["mean"])
    note(sec, "contrast prior", "normal(0, 0.2)", "as preregistered", "Model specification: fitted here with exactly this prior (03_bayes.py).")
    main2, sd2 = B["shift2"]["main"]["contrasts"], B["shift2"]["seeds"]
    rng2 = lambda h, f: (min(f(x[h]) for x in sd2.values()), max(f(x[h]) for x in sd2.values()))
    for h, lab, (est, lo, hi, bf) in (("H1", "discussion - control", ("+0.10", "-0.01", "+0.22", "2.6")),
                                      ("H2", "exposure - control", ("+0.08", "-0.03", "0.20", "1.3"))):
        check_mc(sec, f"{lab}: estimate", est, main2[h]["median"], *rng2(h, lambda x: x["median"]))
        check_mc(sec, f"{lab}: HDI lower", lo, main2[h]["hdi"][0], *rng2(h, lambda x: x["hdi"][0]))
        check_mc(sec, f"{lab}: HDI upper", hi, main2[h]["hdi"][1], *rng2(h, lambda x: x["hdi"][1]))
        check_mc(sec, f"{lab}: BF+0", bf, main2[h]["bf"], *rng2(h, lambda x: x["bf"]),
                 comment="" if h == "H1" else "The paper quotes the original run (1.34; see supplementaries/). Every fit gives 'anecdotal' evidence.")
    check_true(sec, "'anecdotal' evidence (1 < BF < 3, Lee & Wagenmakers)", "anecdotal", 1 < main2["H2"]["bf"] < main2["H1"]["bf"] < 3,
               f"{main2['H1']['bf']:.2f}, {main2['H2']['bf']:.2f}")
    for h, p, tex in (("H1", ".96", "than in the control condition was .96 (H1)"), ("H2", ".91", "it was .91 (H2)")):
        check_mc(sec, f"{h}: posterior probability of a positive contrast", "0" + p, main2[h]["p_pos"], *rng2(h, lambda x: x["p_pos"]), tex=tex)
    half, dbl = B["shift2"]["prior_0.1"]["contrasts"], B["shift2"]["prior_0.4"]["contrasts"]
    tex = "which gave 3.4 and 1.5 for H1, and 2.0 and 0.8 for H2"
    check_mc(sec, "H1 BF, contrast prior halved to N(0, 0.1)", "3.4", half["H1"]["bf"], tex=tex,
             comment="The original run recorded 3.35.")
    check_mc(sec, "H1 BF, contrast prior doubled to N(0, 0.4)", "1.5", dbl["H1"]["bf"], tex=tex)
    check_mc(sec, "H2 BF, contrast prior halved to N(0, 0.1)", "2.0", half["H2"]["bf"], tex=tex)
    check_mc(sec, "H2 BF, contrast prior doubled to N(0, 0.4)", "0.8", dbl["H2"]["bf"], tex=tex)
    for h, (plo, phi) in (("H1", ("2.6", "2.7")), ("H2", ("1.3", "1.4"))):
        vals = [main2[h]["bf"]] + [x[h]["bf"] for x in sd2.values()]
        check_mc(sec, f"{h} BF, smallest of five seeds", plo, min(vals))
        check_mc(sec, f"{h} BF, largest of five seeds", phi, max(vals))
    pm, pbig = B["shift2"]["perm"], B["shift2"]["perm_1e6"]
    for h, p in (("H1", ".045"), ("H2", ".069")):
        se = (pbig[h]["p"] * (1 - pbig[h]["p"]) / 10000) ** 0.5
        check_mc(sec, f"{h} one-sided permutation p", p, pm[h]["p"], pbig[h]["p"] - 2 * se, pbig[h]["p"] + 2 * se,
                 comment=f"10,000 shuffles here: {pm[h]['p']:.4f}; 1,000,000 shuffles: {pbig[h]['p']:.4f} (a 10,000-shuffle run varies by about ±{2 * se:.3f}).")
    for a_, p in (("exposure", "34"), ("discussion", "39"), ("control", "18")):
        v = sh2["toward_wrong"][a_]
        check(sec, f"jurors moving toward a wrong T1 majority, {a_} (%)", p, v["pct"], f"{v['moved_toward']}/{v['jurors']} jurors in {v['juries']} juries")
    for a_, (est, lo, hi) in (("exposure", ("+15.8", "+5.9", "+25.7")), ("discussion", ("+20.3", "+9.2", "+31.2"))):
        v, r = sh2["toward_wrong"][f"{a_}-control"], r2[f"toward_wrong/{a_}-control"]
        check(sec, f"{a_} - control, toward a wrong majority (points)", est, v["est"])
        check_mc(sec, f"{a_} - control: CI lower", lo, v["ci"][0], *r["lo"], comment=f"400,000-resample bound {r['pooled'][0]:+.1f}")
        check_mc(sec, f"{a_} - control: CI upper", hi, v["ci"][1], *r["hi"], comment=f"400,000-resample bound {r['pooled'][1]:+.1f}")
    a2 = d2["accuracy"]
    check(sec, "jury majority accuracy at T1 (%)", "59.3", a2["majority_T1"]["pct"], f"{a2['majority_T1']['correct']}/{a2['majority_T1']['of']}")
    check(sec, "jury majority accuracy at T2 (%)", "59.0", a2["majority_T2"]["pct"], f"{a2['majority_T2']['correct']}/{a2['majority_T2']['of']}")

    # ------------------------------------------------------------------ Figure 2 (numbers behind fig-shift.png)
    sec = "Figure 2"                      # fig_shift.py draws the figure and writes the plotted numbers
    fig = (C.RESULTS / "fig_shift_numbers.md").read_text(encoding="utf-8")
    for exp, d, title in (("exp1", d1, "## Experiment 1"), ("exp2", d2, "## Experiment 2")):
        block = fig.split(title)[1].split("## ")[0]
        for a_ in C.CONDS:
            mm = re.search(rf"\| {a_} \| (\d+) \| ([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", block)
            r = d["ci_seed_ranges"][f"score/{a_}"]
            v = d["shift"]["score"][a_]
            check(sec, f"{exp} {a_}: plotted mean", mm.group(2), v["mean"])
            check_mc(sec, f"{exp} {a_}: error bar lower", mm.group(3), v["ci"][0], *r["lo"])
            check_mc(sec, f"{exp} {a_}: error bar upper", mm.group(4), v["ci"][1], *r["hi"])

    # ------------------------------------------------------------------ Introduction (DC-Debates)
    sec = "Introduction"
    below = Q["tiers_of_those"]
    check_true(sec, "error rate above 50% on difficult DC-Debates items", "> 50% error", len(below) > 0 and all(t >= 3 for t in below.values()),
               f"{len(below)} of 24 transcripts have individual accuracy below 50%, all in tiers 3-4",
               "Of the six hard transcripts used here, five were below 50% in that study (transcript 18 was at "
               f"{100 * Q['individual_accuracy_by_transcript_all_24']['18']:.0f}%).")

    write_report("report.md", "Main text: the paper's numbers against the values computed from the public data",
                 "The numbers from the abstract to the General Discussion, computed from the public data by the scripts in this "
                 "folder (see README.md). Generated by `05_check_paper.py`; do not edit by hand. The pooled sentences at the end of "
                 "Experiment 2 Results are in `appendix_report.md`.", "report_rows")


if __name__ == "__main__":
    main()
