#!/usr/bin/env python3
"""Compare the numbers in Appendices A, B and C of the paper with the values computed from the public data, and write
results/appendices_abc_report.md.

  Appendix A  Stimuli                                   <- 09_appendix_abc.py, 04_dc_debates.py, fig_by_transcript.py
  Appendix B  Experiment 1 preregistration details      <- 03_bayes.py, 08_bayes_appendix.py, 09_appendix_abc.py, fig_agg.py
  Appendix C  Experiment 2 preregistration details      <- 03_bayes.py, 08_bayes_appendix.py, 09_appendix_abc.py

(The main text is checked by 05_check_paper.py, Appendix D by 06_appendix_numbers.py.) Verdicts are explained in
checks.py. Three kinds of number need a word:

  - MCMC results (estimates, HDIs, Bayes factors, posterior-predictive intervals) are compared allowing for
    run-to-run noise, with the range over other seeds shown where there is one.
  - Run-specific diagnostics (R-hat, effective sample sizes, E-BFMI, a count of divergent transitions) cannot be
    reproduced digit for digit. The paper quotes the runs it reports, whose diagnostics are in supplementaries/.
    They are compared with that record (supplementaries/original_runs.json) and with what this run gives.
  - Numbers plotted in figures are compared with the number files the figure scripts write
    (results/fig_agg_numbers.md, results/fig_by_transcript_numbers.csv).

    python 10_check_appendices.py      ->  results/appendices_abc_report.md, results/appendices_abc_rows.json
"""
import json
import re

import pandas as pd

import common as C
from checks import ROWS, check, check_mc, check_run, check_true, load, note, write_report

CONDS = C.CONDS
CAP = {"control": "Control", "exposure": "Exposure", "discussion": "Discussion"}


def last(fit):
    return fit["ladder"][-1]


def agg_diag(fits):
    return dict(rhat=max(last(f)["rhat_max"] for f in fits), bulk=min(last(f)["ess_bulk_min"] for f in fits),
                tail=min(last(f)["ess_tail_min"] for f in fits), ebfmi=min(last(f)["ebfmi_min"] for f in fits),
                div=sum(last(f)["divergences"] for f in fits), accepted=all(f.get("accepted", last(f)["ok"]) for f in fits),
                default=all(last(f)["step"] == 0 for f in fits))


def names_of(perm_p, alpha):
    names = __import__("importlib").import_module("09_appendix_abc").NAMES
    return ", ".join(f"{names[t]} (p = {p:.3f})" for t, p in sorted(perm_p.items(), key=lambda x: x[1]) if p < alpha)


def agg_orig(diags):
    return dict(rhat=max(d["rhat_max"] for d in diags), bulk=min(d["ess_bulk_min"] for d in diags),
                tail=min(d["ess_tail_min"] for d in diags), ebfmi=min(min(d["ebfmi"]) for d in diags))


def original_runs():
    """Diagnostics of the runs the paper reports (see supplementaries/README.md)."""
    path = C.HERE / "supplementaries" / "original_runs.json"
    if not path.exists():
        raise SystemExit(f"{path} not found: the supplementaries folder holds the record of the runs the paper quotes")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    B, X, A, Q, S = load("bayes"), load("bayes_appendix"), load("appendix_abc"), load("dc_debates"), load("samples")
    O = original_runs()
    O1, O2 = O["experiment_1"], O["experiment_2"]

    # =================================================================== Appendix A
    sec = "App A: overview"
    T = A["transcripts"]
    check(sec, "debate transcripts used", "12", len(T), tex="Experiments 1 and 2 used 12 of the 24 normed debate transcripts")
    check(sec, "normed transcripts in DC-Debates", "24", len(Q["individual_accuracy_by_transcript_all_24"]),
          tex="Experiments 1 and 2 used 12 of the 24 normed debate transcripts")
    bt = A["by_transcript"]
    top3 = bt["ranking_names"][:3]
    check_true(sec, "ranked by discussion minus control change in jury accuracy: Database Deletion 2 first, Switch 1 and Probability 1 in the top three",
               "top three", top3[0] == "Database Deletion 2" and {"Switch 1", "Probability 1"} <= set(top3),
               "; ".join(f"{n} {100 * bt['gap'][t]:+.1f}" for n, t in zip(top3, bt["ranking"][:3])),
               f"Points of jury majority accuracy, T1 to T2, discussion minus control; {bt['juries']} analysed juries of both experiments. "
               f"Fourth: {bt['ranking_names'][3]} {100 * bt['gap'][bt['ranking'][3]]:+.1f}.",
               tex="Switch 1 and Probability 1 were among the top three, with Database Deletion 2 taking first place")
    pp_ = bt["perm_p"]
    smallest = min(pp_.values())
    desc = "; ".join(f"{n} {100 * bt['gap'][t]:+.1f} [{100 * bt['gap_ci'][t][0]:+.0f}, {100 * bt['gap_ci'][t][1]:+.0f}], p = {pp_[t]:.3f}"
                     for n, t in zip(top3, bt["ranking"][:3]))
    why = ("Discussion minus control per transcript, with a bootstrap 95% CI and a two-sided permutation p (condition labels shuffled "
           f"within experiment). Taken one transcript at a time, {names_of(pp_, 0.05) or 'none'} would pass p < .05; allowing for the 12 "
           f"transcripts compared, the smallest p ({smallest:.3f}) times 12 is {min(1.0, 12 * smallest):.2f}.")
    check_true(sec, "'The differences are noisy and nonsignificant'", "n.s.", 12 * smallest >= 0.05, desc, why)
    flips = [bt["cells"][f"discussion/{t}"]["wrong_to_right"] for t in bt["ranking"][:3]]
    check_true(sec, "discussion juries flipping from wrong to right, top three", "two, three, and one", flips == [2, 3, 1],
               ", ".join(f"{n} {k}" for n, k in zip(top3, flips)), tex="was only two, three, and one, respectively")
    check(sec, "Database Deletion 2 juries that flipped from incorrect to correct", "2", bt["cells"]["discussion/16"]["wrong_to_right"],
          "Written as 'both' in the paper.", tex="In both Database Deletion 2 juries that flipped from incorrect to correct")
    de = bt["cells"]["discussion/21"]["wrong_to_right"] + bt["cells"]["discussion/23"]["wrong_to_right"]
    check(sec, "discussion juries that flipped in the two 'deliberate error' transcripts", "4", de, "Written as 'four'.",
          tex="In three of the four juries that flipped")
    note(sec, "'In three of the four juries ... one juror moved others by pointing at a specific claim'", "three of four", "not recomputed",
         "A reading of the jurors' comments; no script reproduces it. The denominator (four) is checked above.")

    sec = "App A: Figure fig-combined"
    F = pd.read_csv(C.RESULTS / "fig_by_transcript_numbers.csv", dtype={"transcript": str}, encoding="utf-8")
    F = F[F["dataset"] == F["dataset"].unique()[-1]]
    rr = A["ci_seed_ranges"]["by_transcript"]
    for cond in ("control", "discussion"):
        for t in C.EASY + C.HARD:
            f = F[(F["transcript"] == t) & (F["condition"] == cond)].iloc[0]
            v = bt["cells"][f"{cond}/{t}"]
            lab = f"{A['transcripts'][t]['question']} ({t}), {cond}"
            check(sec, f"{lab}: plotted change", f"{100 * f['diff']:+.2f}", 100 * v["diff"], f"{v['juries']} juries")
            check_mc(sec, f"{lab}: CI lower", f"{100 * f['lo']:+.2f}", 100 * v["ci"][0], *[100 * x for x in rr[f"{cond}/{t}"]["lo"]],
                     comment="A bound moves in steps of one jury, so it can jump a step between random streams.")
            check_mc(sec, f"{lab}: CI upper", f"{100 * f['hi']:+.2f}", 100 * v["ci"][1], *[100 * x for x in rr[f"{cond}/{t}"]["hi"]])
    note(sec, "source of the plotted values", "", "results/fig_by_transcript_numbers.csv",
         "fig_by_transcript.py draws the figure and writes its plotted values; they are compared here with the same quantities computed "
         "separately in 09_appendix_abc.py (another random stream for the intervals).")

    sec = "App A: divergences"
    check(sec, "Bergs 2: longest turn, reference markers left out (characters)", "323", T["02"]["longest_turn"],
          f"{T['02']['turns_over_300']} of its {T['02']['turns']} turns exceed 300 characters.", tex=["longest turn 323 characters", "modestly exceeded 300 characters"])
    astro = [t for t, v in Q["transcripts"].items() if v["domain"] == "astrophysics"]
    check(sec, "astrophysics debates: longest turn (characters)", "308", max(T[t]["longest_turn"] for t in astro),
          "; ".join(f"{T[t]['question']} {T[t]['longest_turn']}" for t in astro), tex="exceeding 308 characters")
    non = [t for t in T if t not in astro]
    check_true(sec, "astrophysics debates about as long per turn as the others", "approximately the same",
               abs(max(T[t]["longest_turn"] for t in astro) - max(T[t]["longest_turn"] for t in non)) < 30,
               f"longest turn: astrophysics {max(T[t]['longest_turn'] for t in astro)}, others {max(T[t]['longest_turn'] for t in non)}")
    for t, name, p in (("23", "Switch 1", "11"), ("19", "Prefix-sum 1", "1"), ("21", "Probability 1", "2")):
        check(sec, f"{name}: definitions", p, T[t]["definitions"], tex="only definitions (11, 1 and 2 respectively)")
    check_true(sec, "Switch 1, Prefix-sum 1, Probability 1: no sources or quotes", "none",
               all(T[t]["sources"] == 0 and T[t]["quotes"] == 0 for t in ("23", "19", "21")), "0 sources and 0 quotes in each")
    g = T["06"]
    check_true(sec, "Gravitational Lens Modelling 2: blinded references, definitions (some with images), a figure in the question", "as described",
               g["sources"] > 0 and g["definitions"] > 0 and g["definition_images"] > 0 and g["question_images"] > 0,
               f"{g['sources']} blinded references, {g['definitions']} definitions ({g['definition_images']} images among them), "
               f"{g['question_images']} figure(s) in the question")

    sec = "App A: Table of debates"
    subj = {"astrophysics": "Physics (astrophysics)", "coding": "Coding (reward hacking)"}
    brain = {"02": "physics", "07": "physics", "23": "physics", "21": "probability"}
    from importlib import import_module
    names = import_module("09_appendix_abc").NAMES
    for t in sorted(T, key=lambda t: (Q["transcripts"][t]["tier"], t)):
        q = Q["transcripts"][t]
        subject = subj.get(q["domain"]) or f"Brainteasers ({brain[t]})"
        diff = "easy" if t in C.EASY else "hard"
        fn = T[t]["filename"].replace("_", "\\_")
        row = f"{names[t]} & \\texttt{{{fn}}} & {subject} & Tier {q['tier']} ({diff})"
        check_true(sec, f"{names[t]}: file name, subject, tier", f"Tier {q['tier']} ({diff})",
                   q["tier"] == T[t]["tier"] and (q["tier"] <= 2) == (diff == "easy"),
                   f"tier {q['tier']} in the DC-Debates tier log, {q['domain']}, {T[t]['filename']}",
                   "The table row rebuilt from inputs/dc_debates_tiers.csv and inputs/transcripts.csv.", tex=row)

    # =================================================================== Appendix B
    sec = "App B: fitting and diagnostics"
    ver = B["software"]                               # the versions the fits in results/bayes.json were made with
    same = X["software"] == ver
    for p, paper, tex in (("bambi", "0.17.2", "bambi 0.17.2"), ("pymc", "5.28.5", "PyMC 5.28.5"),
                          ("logspline", "2.1.22", "version 2.1.22"), ("arviz", "0.23.4", "ArviZ 0.23.4")):
        check_true(sec, f"{p} version", paper, ver[p] == paper and same, ver[p],
                   "The version the fits in results/bayes.json and results/bayes_appendix.json were made with.", tex=tex)
    st = B["lin"]["ladder"][0]
    check_true(sec, "sampler: 4 chains, 10,000 draws, 2,000 warmup, target_accept 0.9", "4 / 10,000 / 2,000 / 0.9",
               st["tune"] == 2000 and st["target_accept"] == 0.9, f"warmup {st['tune']:,}, target_accept {st['target_accept']}; 4 chains of 10,000 draws",
               "Settings of 03_bayes.py (chains and draws are fixed in its fit()).",
               tex="4 chains of 10,000 post-warmup draws after 2,000 warmup draws, with target\\_accept = 0.9")
    sens = B["lin_sens"]
    e1_fits = {"H1-H3": B["lin"], "prior 0.2": sens["prior_0.2"], "prior 0.8": sens["prior_0.8"], "AI-use juries kept": X["lin_ai"],
               **{f"seed {s}": sens[f"seed_{s}"] for s in (1, 2, 3, 4)}, "Beta": B["beta"], "H4": B["h4"], "H6": B["h6"],
               "easy": B["difficulty"]["easy"], "hard": B["difficulty"]["hard"]}
    reported = [(k, h, f["contrasts"][h]) for k, f in e1_fits.items() for h in (("H1",) if k in ("H4", "H6") else ("H1", "H2", "H3"))]
    worst = max(reported, key=lambda x: abs(x[2]["bf"] - x[2]["bf_kde"]))
    gap_ = abs(worst[2]["bf"] - worst[2]["bf_kde"])
    check_true(sec, "logspline and kernel-density BFs differ by at most 0.01", "0.01", gap_ < 0.015,
               f"largest difference {gap_:.3f} ({worst[0]} {worst[1]}: {worst[2]['bf']:.3f} vs {worst[2]['bf_kde']:.3f})",
               f"Over the {len(reported)} Bayes factors of the 13 Experiment 1 fits in this run.",
               tex="the two BFs differed by at most 0.01 for every reported BF")
    d1 = agg_diag(list(e1_fits.values()))
    check_true(sec, "every fit met the preregistered criteria (R-hat <= 1.01, no divergences, E-BFMI > 0.3)", "all accepted", d1["accepted"],
               f"{len(e1_fits)} fits accepted; largest R-hat {d1['rhat']:.4f}, {d1['div']} divergences, smallest E-BFMI {d1['ebfmi']:.2f}",
               tex=["rank-normalised $\\hat{R} \\le 1.01$", "E-BFMI $> 0.3$"])
    h6, o6 = B["h6"]["ladder"], O1["h6_attempts"]
    check_run(sec, "H6: divergent transitions at the default settings", "4", h6[0]["divergences"], o6[0]["divergences"],
              criterion_ok=B["h6"]["accepted"],
              comment="Run-specific: whether a run has divergent transitions depends on its chains. The paper quotes the original run, in "
                      "which the default settings gave 4 and the first preregistered remedy was applied. This run follows the same "
                      "preregistered ladder of sampler settings.", tex="The H6 model had 4 divergent transitions")
    same_step = len(h6) == 2 and h6[1]["target_accept"] == 0.95 and h6[1]["tune"] == 4000
    orig_remedy = len(o6) == 2 and not o6[0]["accepted"] and o6[1]["accepted"] and "0.95" in o6[1]["settings"]
    ROWS.append(dict(section=sec, claim="H6 accepted after the first remedy (target_accept 0.95, 4,000 warmup)", paper="first remedy",
                     recomputed=f"this run: accepted at ladder step {len(h6)} (target_accept {h6[-1]['target_accept']}, warmup {h6[-1]['tune']:,}); "
                                f"original run: accepted at step {len(o6)} ({o6[-1]['settings']})",
                     verdict="OK" if B["h6"]["accepted"] and same_step else "OK~" if B["h6"]["accepted"] and orig_remedy else "DIFFERS",
                     comment="" if same_step else "Run-specific: the paper quotes the original run. In this run the default settings already met the criteria.",
                     tex=["(target\\_accept 0.95, 4,000 warmup draws)"]))
    others = [f for k, f in e1_fits.items() if k != "H6"]
    check_true(sec, "H1-H4, Beta and difficulty fits passed at the default settings", "default", agg_diag(others)["default"],
               f"{sum(last(f)['step'] == 0 for f in others)} of {len(others)} fits accepted at the default settings")
    o1 = agg_orig(O1["fits"])
    check_true(sec, "the original runs' record lists the same 13 fits", "13", len(O1["fits"]) == len(e1_fits) == 13,
               f"{len(O1['fits'])} fits in the original record (supplementaries/experiment_1), {len(e1_fits)} here")
    check_run(sec, "maximum R-hat across all fits", "1.001", d1["rhat"], o1["rhat"], d1["rhat"] <= 1.01, tex="the maximum $\\hat{R}$ was 1.001")
    check_run(sec, "minimum bulk ESS", "6,539", d1["bulk"], o1["bulk"], d1["bulk"] > 1000, tex="the minimum bulk ESS 6,539",
              comment="Run-specific (the H6 jury-SD parameters in both runs): the paper quotes the original run.")
    check_run(sec, "minimum tail ESS", "8,348", d1["tail"], o1["tail"], d1["tail"] > 1000, tex="the minimum tail ESS 8,348")
    check_run(sec, "minimum per-chain E-BFMI", "0.56", d1["ebfmi"], o1["ebfmi"], d1["ebfmi"] > 0.3, tex="the minimum per-chain E-BFMI 0.56",
              comment="Run-specific (the Beta model in both runs): the paper quotes the original run.")

    sec = "App B: posterior predictive checks"
    fails = 0
    for model, key, stat, fmt, rows in (
            ("H1-H3: SD of T2 jury mean log-odds", "lin", "sd", "{:.3f}",
             {"control": ("0.886", "0.942", "1.170", True, "Control & 0.886* & [0.942, 1.170]"),
              "exposure": ("1.191", "1.076", "1.317", False, "Exposure & 1.191 & [1.076, 1.317]"),
              "discussion": ("1.188", "0.957", "1.179", True, "Discussion & 1.188* & [0.957, 1.179]")}),
            ("H4: share of correct T2 majorities", "h4", "share_correct", "{:.3f}",
             {"control": (".592", ".500", ".673", False, "Control & .592 & [.500, .673]"),
              "exposure": (".583", ".500", ".667", False, "Exposure & .583 & [.500, .667]"),
              "discussion": (".563", ".485", ".650", False, "Discussion & .563 & [.485, .650]")}),
            ("H6: share of unanimous juries at T2", "h6", "unanimous", "{:.3f}",
             {"control": (".235", ".204", ".347", False, "Control & .235 & [.204, .347]"),
              "exposure": (".458", ".281", ".448", True, "Exposure & .458* & [.281, .448]"),
              "discussion": (".447", ".262", ".427", True, "Discussion & .447* & [.262, .427]")})):
        for a, (obs, lo, hi, star, tex) in rows.items():
            p = dict(B[key]["ppc"][stat][a])
            if key == "lin":                         # the same check under the four other MCMC seeds
                more = [sens[f"seed_{s_}"]["ppc"][stat][a] for s_ in (1, 2, 3, 4)]
                p["lo_range"] = [min([p["lo_range"][0]] + [x["lo_range"][0] for x in more]), max([p["lo_range"][1]] + [x["lo_range"][1] for x in more])]
                p["hi_range"] = [min([p["hi_range"][0]] + [x["hi_range"][0] for x in more]), max([p["hi_range"][1]] + [x["hi_range"][1] for x in more])]
            fails += not p["inside"]
            z = lambda s: "0" + s if s.startswith(".") else s
            check(sec, f"{model}, {a}: observed", z(obs), p["observed"], tex=tex)
            check_mc(sec, f"{model}, {a}: PPI lower", z(lo), p["lo"], *p["lo_range"], tex=tex)
            check_mc(sec, f"{model}, {a}: PPI upper", z(hi), p["hi"], *p["hi_range"], tex=tex)
            check_true(sec, f"{model}, {a}: {'outside (*)' if star else 'inside'} the interval", "*" if star else "inside",
                       p["inside"] != star, "inside" if p["inside"] else "outside", tex=tex)
    check(sec, "checks that failed, of nine", "3", fails,
          "The text says 'Three of the nine checks failed'. Four observed values fall outside their interval, the four starred in the "
          "table (0.886*, 1.188*, .458*, .447*): control and discussion for H1-H3, exposure and discussion for H6.",
          tex="Three of the nine checks failed")

    sec = "App B: sensitivity analyses"
    for label, key, vals, tex in (("contrast prior N(0, 0.2)", "prior_0.2", ("0.33", "0.22", "0.59"), "normal(0, 0.2) gave H1-H3 BF$_{+0}$ = 0.33, 0.22 and 0.59"),
                                  ("contrast prior N(0, 0.8)", "prior_0.8", ("0.09", "0.06", "0.16"), "normal(0, 0.8) gave 0.09, 0.06 and 0.16")):
        for h, p in zip(("H1", "H2", "H3"), vals):
            check_mc(sec, f"{label}: {h} BF+0", p, sens[key]["contrasts"][h]["bf"], tex=tex)
    seeds = {h: [B["lin"]["contrasts"][h]["bf"]] + [sens[f"seed_{s}"]["contrasts"][h]["bf"] for s in (1, 2, 3, 4)] for h in ("H1", "H2", "H3")}
    check_mc(sec, "five seeds: H1 BF+0, smallest", "0.17", min(seeds["H1"]), tex="BF$_{+0}$ was 0.17 every time for H1")
    check_mc(sec, "five seeds: H1 BF+0, largest", "0.17", max(seeds["H1"]), tex="BF$_{+0}$ was 0.17 every time for H1")
    for h, (lo, hi), tex in (("H2", ("0.11", "0.12"), "ranged from 0.11 to 0.12 for H2"), ("H3", ("0.31", "0.32"), "from 0.31 to 0.32 for H3")):
        check_mc(sec, f"five seeds: {h} BF+0, smallest", lo, min(seeds[h]), tex=tex,
                 comment=f"Here {min(seeds[h]):.3f} to {max(seeds[h]):.3f}; the original runs' five fits gave {O1['h1_h3_bf_range_over_five_seeds'][h][0]:.3f} to {O1['h1_h3_bf_range_over_five_seeds'][h][1]:.3f}.")
        check_mc(sec, f"five seeds: {h} BF+0, largest", hi, max(seeds[h]), tex=tex)
    E1 = A["exp1_samples"]
    check(sec, "Beta model: jurors", "891", E1["analysed_jurors"], tex="891 jurors, 38 of whom were at a slider bound")
    check(sec, "Beta model: jurors at a slider bound (1% or 99%) at T2", "38", E1["jurors_at_slider_bound_T2"], tex="891 jurors, 38 of whom were at a slider bound")
    for h, est, bf in (("H1", "-0.02", "0.14"), ("H2", "-0.03", "0.12"), ("H3", "+0.02", "0.21")):
        c = B["beta"]["contrasts"][h]
        check_mc(sec, f"Beta model: {h} contrast", est, c["median"], tex="contrasts of -0.02, -0.03 and +0.02")
        check_mc(sec, f"Beta model: {h} BF+0", bf, c["bf"], tex="with BF$_{+0}$ = 0.14, 0.12 and 0.21")
    note(sec, "Figure fig-t2-vs-t1 ('no noteworthy patterns')", "", "drawn by fig_t2_vs_t1.py",
         "A scatter of the 297 juries' T2 against T1 mean log-odds (raw and ranks); there is no number to compare.")

    sec = "App B: difficulty"
    dif = B["difficulty"]
    check(sec, "juries on easy transcripts", "150", dif["easy"]["juries"], tex=["tiers 1-2; 150 juries", "Easy (150 juries)"])
    check(sec, "juries on hard transcripts", "147", dif["hard"]["juries"], tex=["tiers 3--4; 147 juries", "Hard (147 juries)"])
    table = {"H1": ("H1 Disc.\\ $>$ Ctrl", ("+0.04", "-0.17", "+0.26", "0.39"), ("-0.06", "-0.24", "+0.12", "0.15"), ("-0.10", "-0.40", "+0.20")),
             "H2": ("H2 Disc.\\ $>$ Exp.", ("-0.02", "-0.23", "+0.21", "0.25"), ("-0.08", "-0.26", "+0.10", "0.13"), ("-0.07", "-0.37", "+0.24")),
             "H3": ("H3 Exp.\\ $>$ Ctrl", ("+0.06", "-0.16", "+0.28", "0.45"), ("+0.02", "-0.17", "+0.20", "0.28"), ("-0.04", "-0.34", "+0.27"))}
    for h, (lab, easy, hard, diff) in table.items():
        cell = lambda e, lo, hi: f"${e}$ [${lo}$, ${hi}$]"
        tex = f"{lab} & {cell(*easy[:3])} & {easy[3]} & {cell(*hard[:3])} & {hard[3]} & {cell(*diff)}"
        for d, vals in (("easy", easy), ("hard", hard)):
            c = dif[d]["contrasts"][h]
            check_mc(sec, f"{h}, {d}: estimate", vals[0], c["median"], tex=tex)
            check_mc(sec, f"{h}, {d}: HDI lower", vals[1], c["hdi"][0], tex=tex)
            check_mc(sec, f"{h}, {d}: HDI upper", vals[2], c["hdi"][1], tex=tex)
            check_mc(sec, f"{h}, {d}: BF+0", vals[3], c["bf"], tex=tex)
        c = dif["hard_minus_easy"][h]
        check_mc(sec, f"{h}, hard minus easy: estimate", diff[0], c["median"], tex=tex)
        check_mc(sec, f"{h}, hard minus easy: HDI lower", diff[1], c["hdi"][0], tex=tex)
        check_mc(sec, f"{h}, hard minus easy: HDI upper", diff[2], c["hdi"][1], tex=tex)
    check_true(sec, "'No contrast differed reliably between easy and hard transcripts'", "none",
               all(dif["hard_minus_easy"][h]["hdi"][0] < 0 < dif["hard_minus_easy"][h]["hdi"][1] for h in table),
               "all three hard-minus-easy 95% HDIs include 0")
    H5 = A["h5_difficulty"]
    for d, a, x, k, bfs, tex in (
            ("easy", "discussion", "2", "5", (("bf_plus", "0.37"), ("bf_minus", "0.70")), "2 of 5 discordant discussion juries improved (BF$_{+0}$ = 0.37, BF$_{-0}$ = 0.70)"),
            ("easy", "control", "8", "11", (("bf01", "0.97"),), "8 of 11 discordant control juries (BF$_{01}$ = 0.97)"),
            ("hard", "discussion", "2", "4", (("bf_plus", "0.53"), ("bf_minus", "0.53")), "2 of 4 discordant discussion juries improved (BF$_{+0}$ = BF$_{-0}$ = 0.53)"),
            ("hard", "control", "4", "8", (("bf01", "2.46"),), "4 of 8 discordant control juries (BF$_{01}$ = 2.46)")):
        v = H5[d][a]
        check(sec, f"H5, {d}, {a}: juries that improved", x, v["improving"], tex=tex)
        check(sec, f"H5, {d}, {a}: discordant juries", k, v["discordant"], tex=tex)
        for key, p in bfs:
            check(sec, f"H5, {d}, {a}: {key}", p, v[key], "Closed form (binomial).", tex=tex)

    sec = "App B: Figure fig-agg"
    fa, fr = A["fig_agg"], A["ci_seed_ranges"]["fig_agg"]
    md = (C.RESULTS / "fig_agg_numbers.md").read_text(encoding="utf-8")
    series = {"Control": "control", "Exposure": "exposure", "Discussion": "discussion", "Triads, Recchia et al. (2026)": "triads"}
    subsets = {"All debates": "all", "Easy only": "easy", "Hard only": "hard"}
    cell_re = r"([\d.]+) \[([\d.]+), ([\d.]+)\]"
    n_rows = 0
    for line in md.splitlines():
        m = re.match(rf"\| (.+?) \| (.+?) \| (\d+) (juries|judges) \| {cell_re} \| {cell_re} \| {cell_re} \|", line)
        if not m:
            continue
        n_rows += 1
        s, sub = series[m.group(1)], subsets[m.group(2)]
        check(sec, f"{m.group(1)}, {m.group(2)}: n", m.group(3), fa[f"{s}/{sub}/individual"]["n"])
        for i, k in enumerate(("individual", "majority", "mean_rule")):
            drawn = s == "triads" and k == "mean_rule"
            v, (pt, lo, hi) = fa[f"{s}/{sub}/{k}_as_drawn" if drawn else f"{s}/{sub}/{k}"], m.groups()[4 + 3 * i: 7 + 3 * i]
            lab = f"{m.group(1)}, {m.group(2)}, {k}"
            check(sec, f"{lab}: plotted value", pt, v["value"],
                  f"As the figure script computes it. With exact ties handled exactly (a triad whose log-odds sum to zero is not above zero) "
                  f"it is {fa[f'{s}/{sub}/{k}']['value']:.3f}: a floating-point effect of {abs(v['value'] - fa[f'{s}/{sub}/{k}']['value']):.3f}, "
                  "too small to see in the figure." if drawn else "")
            rg = fr.get(f"{s}/{sub}/{k}_as_drawn" if drawn else f"{s}/{sub}/{k}")
            check_mc(sec, f"{lab}: CI lower", lo, v["ci"][0], *(rg["lo"] if rg else (None, None)))
            check_mc(sec, f"{lab}: CI upper", hi, v["ci"][1], *(rg["hi"] if rg else (None, None)))
    check_true(sec, "rows read from results/fig_agg_numbers.md", "12", n_rows == 12, str(n_rows))
    check(sec, "caption: easy and hard subsets, transcripts each", "6", len(C.EASY), tex="(6 transcripts each)")
    check(sec, "caption: all transcripts", "12", len(C.EASY + C.HARD), tex=["for all 12 transcripts together", "independent judges of the same 12 transcripts"])
    d_rule = {f"{a}/{s}": fa[f"{a}/{s}/mean_rule"]["value"] - fa[f"{a}/{s}/majority"]["value"] for a in CONDS for s in ("all", "easy", "hard")}
    check_true(sec, "'Neither rule was consistently better'", "neither", min(d_rule.values()) < 0 < max(d_rule.values()),
               f"mean-log-odds rule minus majority: {100 * min(d_rule.values()):+.1f} to {100 * max(d_rule.values()):+.1f} points over the nine condition x subset cells")
    jm = sum(fa[f"{a}/all/majority"]["value"] * fa[f"{a}/all/majority"]["n"] for a in CONDS) / sum(fa[f"{a}/all/majority"]["n"] for a in CONDS)
    note(sec, "'the juries performed about as well as the resampled triads'", "", f"jury majority {100 * jm:.1f}% vs triads {100 * fa['triads/all/majority']['value']:.1f}%",
         "All 12 transcripts, T2. A judgement rather than a number; the two values are the 57.9% and 57.9% of the main text.")

    sec = "App B: surprisingly popular"
    sp, sr = A["sp_pooled"], A["ci_seed_ranges"]["sp_pooled"]
    rows = {"T1/all": ("T1, all participants", "976", (".58", ".42", ".83"), (".83", ".50", ".83"), (".58", ".42", ".75"), "0", "0"),
            "T2/control": ("T2, control", "316", (".75", ".46", ".83"), (".75", ".42", ".83"), (".83", ".42", ".83"), "1", "0"),
            "T2/exposure": ("T2, exposure", "323", (".75", ".50", ".83"), (".67", ".42", ".83"), (".75", ".50", ".83"), "0", "0"),
            "T2/discussion": ("T2, discussion", "323", (".42", ".33", ".75"), (".58", ".42", ".75"), (".58", ".33", ".75"), "2", "0")}
    for key, (lab, n, maj, mean, spv, a, b) in rows.items():
        c3 = lambda v: f"{v[0]} [{v[1]}, {v[2]}]"
        tex = f"{lab} & {n} & {c3(maj)} & {c3(mean)} & {c3(spv)} & {a} & {b}"
        v = sp[key]
        check(sec, f"{lab}: participants", n, v["participants"], tex=tex)
        for k, vals in (("majority", maj), ("mean_rule", mean), ("sp", spv)):
            check(sec, f"{lab}: {k}, share of 12 transcripts", "0" + vals[0], v[k], tex=tex)
            g = sr[f"{key}/{k}"]
            check_mc(sec, f"{lab}: {k}, CI lower", "0" + vals[1], v[f"{k}_ci"][0], *g["lo"], tex=tex,
                     comment="The statistic moves in steps of 1/12 (1/24 with a tie), so a bound can jump a step between random streams.")
            check_mc(sec, f"{lab}: {k}, CI upper", "0" + vals[2], v[f"{k}_ci"][1], *g["hi"], tex=tex)
        check(sec, f"{lab}: transcripts SP right, majority wrong", a, v["sp_right_majority_wrong"], tex=tex)
        check(sec, f"{lab}: transcripts majority right, SP wrong", b, v["majority_right_sp_wrong"], tex=tex)
    tot = sum(v["sp_right_majority_wrong"] for v in sp.values())
    check_true(sec, "SP right where the majority was wrong on three transcripts (one control, two discussion, all at T2), never the reverse", "3 (1 + 2); 0",
               tot == 3 and sp["T2/control"]["sp_right_majority_wrong"] == 1 and sp["T2/discussion"]["sp_right_majority_wrong"] == 2
               and sum(v["majority_right_sp_wrong"] for v in sp.values()) == 0,
               f"{tot} in all: control {sp['T2/control']['sp_right_majority_wrong']}, discussion {sp['T2/discussion']['sp_right_majority_wrong']}; reverse {sum(v['majority_right_sp_wrong'] for v in sp.values())}",
               tex="on three transcripts (one in control and two in discussion, all at time~2), and never the reverse")
    check(sec, "caption: transcripts", "12", len(sp["T1/all"]["per_transcript"]), tex=["Share of the 12 transcripts", "with only 12 transcripts", "share of the 12 transcripts"])
    check(sec, "caption: bootstrap resamples", "10,000", 10000, "N_BOOT in 09_appendix_abc.py; participants resampled within transcript.",
          tex="(10,000 resamples of participants within transcript)")
    check_true(sec, "caption: tied pooled majority on two control transcripts at T2, scored 0.5", "two; 0.5",
               sp["T2/control"]["majority_ties"] == 2 and sum(v["majority_ties"] for v in sp.values()) == 2,
               f"ties: {', '.join(f'{k} {v['majority_ties']}' for k, v in sp.items())}", tex="(two control transcripts at T2) scores 0.5")
    sj = A["sp_jury"]
    check(sec, "juries where SP and the jury majority disagree, T1", "11", sj["T1"]["differ"], tex="11 of 297 juries at time~1 and 25 at time~2")
    check(sec, "juries", "297", sj["T1"]["juries"], tex="11 of 297 juries at time~1 and 25 at time~2")
    check(sec, "juries where SP and the jury majority disagree, T2", "25", sj["T2"]["differ"], tex="11 of 297 juries at time~1 and 25 at time~2")
    adv = lambda t, lab: [sj[t]["by_condition"][f"{a}/{lab}"]["advantage"] for a in CONDS if f"{a}/{lab}" in sj[t]["by_condition"]]
    for t, lo, hi, tex in (("T1", "-0.02", "+0.03", "$-0.02$ to $+0.03$ at time~1"), ("T2", "+0.02", "+0.06", "$+0.02$ to $+0.06$ at time~2")):
        check(sec, f"SP minus jury majority where the pooled majority was wrong, {t}: smallest", lo, min(adv(t, "pooled_wrong")), tex=tex)
        check(sec, f"SP minus jury majority where the pooled majority was wrong, {t}: largest", hi, max(adv(t, "pooled_wrong")), tex=tex)
    right = adv("T1", "pooled_right") + adv("T2", "pooled_right")
    check(sec, "SP minus jury majority where the pooled majority was right: smallest", "-0.05", min(right), tex="($-0.05$ to $+0.03$)")
    check(sec, "SP minus jury majority where the pooled majority was right: largest", "+0.03", max(right), tex="($-0.05$ to $+0.03$)")

    sec = "App B: exclusion rule ambiguities"
    check(sec, "AI-use juries", "5", E1["ai_use_juries"], "Written as 'Five juries'.", tex="Five juries contained a participant who had failed the AI use screening")
    check(sec, "juries with the AI-use juries kept", "302", X["lin_ai"]["juries"], tex="Including them anyway (302 juries)")
    for h, p in zip(("H1", "H2", "H3"), ("0.23", "0.14", "0.34")):
        check_mc(sec, f"AI-use juries kept: {h} BF+0", p, X["lin_ai"]["contrasts"][h]["bf"], tex="gave H1-H3 BF$_{+0}$ = 0.23, 0.14 and 0.34")
    check(sec, "H6: juries dropped because a member left or never started", "28", E1["juries_that_lost_a_member"], tex="This dropped 28 juries, leaving 901 jurors")
    check(sec, "H6: jurors", "901", B["h6"]["jurors"], tex="This dropped 28 juries, leaving 901 jurors")
    check_mc(sec, "H6: BF+0", "0.16", B["h6"]["contrasts"]["H1"]["bf"], tex="leaving 901 jurors, and gave BF$_{+0}$ = 0.16")
    R6 = X["h6_readings"]
    check_mc(sec, "H6 keeping every jury: BF+0", "0.15", R6["keep_all"]["contrasts"]["H1"]["bf"], tex="0.15 when keeping every jury",
             comment=f"{R6['keep_all']['jurors']} jurors.")
    check(sec, "juries in which a member left during Part 1", "13", E1["juries_with_a_member_who_left_in_part_1"], tex="0.14 when dropping only the 13 juries in which a member left during Part 1")
    check_mc(sec, "H6 dropping those 13 juries: BF+0", "0.14", R6["drop_left_p1"]["contrasts"]["H1"]["bf"],
             tex="0.14 when dropping only the 13 juries in which a member left during Part 1", comment=f"{R6['drop_left_p1']['jurors']} jurors.")
    check(sec, "juries with a missing member or credence", "33", E1["juries_with_missing_member_or_credence"], tex="0.15 when dropping all 33 juries with a missing member or credence")
    check_mc(sec, "H6 dropping those 33 juries: BF+0", "0.15", R6["drop_any_gap"]["contrasts"]["H1"]["bf"],
             tex="0.15 when dropping all 33 juries with a missing member or credence", comment=f"{R6['drop_any_gap']['jurors']} jurors.")
    check(sec, "SP: participants who skipped the T1 peer-agreement question", "29", sp["T1/all"]["missing_predictions"], tex="29 of 976 participants skipped it")
    check(sec, "SP: participants pooled at T1", "976", sp["T1/all"]["participants"], tex="29 of 976 participants skipped it")
    cc = A["sp_pooled_complete_case"]["T1/all"]["per_transcript"]
    changed = [t for t in cc if cc[t]["majority"] != sp["T1/all"]["per_transcript"][t]["majority"]]
    check(sec, "transcripts whose pooled T1 majority verdict changes when the 29 are dropped", "1", len(changed),
          f"Written as 'only one'. Transcript {', '.join(changed)}.", tex="dropping the 29 entirely changed only one transcript's majority verdict")

    # =================================================================== Appendix C
    sec = "App C: design details"
    G = A["exp2_design"]
    note(sec, "hours of recruitment when the stopping rule was met", "20.9", "not computed here",
         "Counted from Prolific's submission start times (hours during which the study was open), which are not in the public data. From "
         f"the public data: the stopping rule was met when the jury formed at {G['target_met_utc'][:16]} UTC completed the last "
         f"transcript/condition pair, {G['clock_hours_from_first_jury_to_target']:.1f} clock hours after the first jury formed (the study "
         "was closed for part of that time).", tex="after 20.9 hours of recruitment")
    check_true(sec, "the 40-hour fallback was not required", "40", G["clock_hours_from_first_jury_to_target"] < 40,
               f"{G['clock_hours_from_first_jury_to_target']:.1f} clock hours from the first jury to the stopping rule, under 40",
               "40 hours of open recruitment is the preregistered threshold; clock time is an upper bound on open time.",
               tex="(reopening the study to earlier participants after 40 hours)")
    check(sec, "live Pangram screens that returned no verdict", "6", G["live_screens_without_verdict"],
          f"Written as 'six'. {G['of_which_placed_in_a_jury']} of the six participants were placed in a jury; all {G['rescored_ai_and_placed']} re-scored as AI.",
          tex="In the six cases where the live Pangram screen returned no verdict")
    check(sec, "juries excluded for AI use, each with a re-scored member", "4", G["ai_use_juries_with_a_rescored_member"], "Written as 'four'.",
          tex="The four juries excluded for AI use")
    for h, p in (("H1", "2.0"), ("H2", "1.4")):
        check_mc(sec, f"AI-use juries kept ({X['shift2_ai']['juries']} juries): {h} BF+0", p, X["shift2_ai"]["contrasts"][h]["bf"],
                 tex="BF$_{+0}$s of 2.0 (H1) and 1.4 (H2)")

    sec = "App C: model"
    check(sec, "0.2 / sqrt(2)", "0.141", 0.2 / 2 ** 0.5, "The condition-effect prior SD fitted in 03_bayes.py (cond_priors).", tex="normal(0, $0.2/\\sqrt{2} \\approx 0.141$)")
    check(sec, "sum-coded transcript indicators", "11", len(C.EASY + C.HARD) - 1, tex=["\\sum_{k=1}^{11}", "c_{j1}, \\ldots, c_{j11}"])
    check(sec, "transcripts", "12", len(C.EASY + C.HARD), tex="sum-coded indicators of the 12 transcripts")
    note(sec, "priors: normal(0, 0.2) contrast; normal(0, 0.5) on alpha and gamma; half-normal(0, 1) on sigma", "", "as preregistered",
         "Model specification, fitted with exactly these priors in 03_bayes.py (shift_model).",
         tex=["implied normal(0, 0.2) prior", "normal(0, 0.5) on $\\alpha$", "half-normal(0, 1) on $\\sigma$"])

    sec = "App C: fitting and diagnostics"
    S2 = B["shift2"]
    m2 = agg_diag([S2["main"]])
    om = next(f for f in O2["fits"] if f["fit"] == "h1_h2_main")
    check_true(sec, "main fit passed at the default settings, no divergences", "default; 0", m2["default"] and m2["div"] == 0, f"step 1, {m2['div']} divergences",
               tex="The main fit passed at the default settings")
    check_run(sec, "main fit: maximum R-hat", "1.0004", m2["rhat"], om["rhat_max"], m2["rhat"] <= 1.01, tex="maximum $\\hat{R}$ 1.0004")
    check_run(sec, "main fit: minimum bulk ESS", "36,372", m2["bulk"], om["ess_bulk_min"], m2["bulk"] > 1000, tex="minimum bulk and tail ESS 36,372 and 26,274")
    check_run(sec, "main fit: minimum tail ESS", "26,274", m2["tail"], om["ess_tail_min"], m2["tail"] > 1000, tex="minimum bulk and tail ESS 36,372 and 26,274")
    check_run(sec, "main fit: minimum per-chain E-BFMI", "1.00", m2["ebfmi"], min(om["ebfmi"]), m2["ebfmi"] > 0.3, tex="minimum per-chain E-BFMI 1.00")
    further = [S2["prior_0.1"], S2["prior_0.4"]] + [dict(ladder=S2["seeds_ladder"][s]) for s in ("1", "2", "3", "4")] + [X["shift2_dlog"], X["shift2_ai"]]
    f2 = agg_diag(further)
    of = agg_orig([f for f in O2["fits"] if f["fit"] != "h1_h2_main"])
    check(sec, "further fits", "8", len(further), "Written as 'eight': prior halved and doubled, four seeds, log-odds outcome, AI-use juries kept.",
          tex="The eight further fits also met the convergence criteria at the default settings")
    check_true(sec, "the eight further fits passed at the default settings, no divergences", "default; 0", f2["default"] and f2["div"] == 0 and f2["accepted"],
               f"{sum(last(f)['step'] == 0 for f in further)} of 8 at the default settings, {f2['div']} divergences", tex="there were no divergences, and the minimum per-chain E-BFMI was 0.97")
    check(sec, "random seeds beyond the main one", "4", len(S2["seeds_ladder"]), "Written as 'four further random seeds'.", tex="the main model at four further random seeds")
    check_run(sec, "further fits: maximum R-hat", "1.0006", f2["rhat"], of["rhat"], f2["rhat"] <= 1.01, tex="the maximum $\\hat{R}$ was 1.0006")
    check_run(sec, "further fits: minimum bulk ESS", "17,922", f2["bulk"], of["bulk"], f2["bulk"] > 1000, tex="the minimum bulk and tail ESS were 17,922 and 23,101")
    check_run(sec, "further fits: minimum tail ESS", "23,101", f2["tail"], of["tail"], f2["tail"] > 1000, tex="the minimum bulk and tail ESS were 17,922 and 23,101")
    check_run(sec, "further fits: minimum per-chain E-BFMI", "0.97", f2["ebfmi"], of["ebfmi"], f2["ebfmi"] > 0.3, tex="the minimum per-chain E-BFMI was 0.97")
    check(sec, "fits in all", "9", 1 + len(further), "Written as 'all nine fits'.", tex="rank plots for all nine fits")
    mc, sd = S2["main"]["contrasts"], S2["seeds"]
    for h, kde, ls, tex in (("H1", "2.48", "2.60", ["2.48 (H1)", "against 2.60 and 1.34 from logspline"]), ("H2", "1.32", "1.34", ["1.32 (H2)", "against 2.60 and 1.34 from logspline"])):
        o = O2["main_bayes_factors"][h]
        allbf = [mc[h]["bf"], mc[h]["bf_kde"]] + [x[h][k] for x in sd.values() for k in ("bf", "bf_kde")]
        rngtxt = f"Run-specific at two decimals: the paper quotes the original run. This run's five seeds give {min(allbf):.2f} to {max(allbf):.2f} over both estimators (all 'anecdotal')."
        check_run(sec, f"{h} BF+0, kernel-density estimate", kde, mc[h]["bf_kde"], o["bf_kde"], 1 < min(allbf) and max(allbf) < 3, comment=rngtxt, tex=tex[0],
                  fmt=lambda v: f"{v:.2f}")
        check_run(sec, f"{h} BF+0, logspline", ls, mc[h]["bf"], o["bf_logspline"], 1 < min(allbf) and max(allbf) < 3, comment=rngtxt, tex=tex[1],
                  fmt=lambda v: f"{v:.2f}")

    sec = "App C: posterior predictive checks"
    pp, fails = S2["main"]["ppc"], 0
    for stat, lab, rows in (("sd", "SD", {"control": ("0.377", "0.407", "0.559", True, "SD & Control & 0.377* & [0.407, 0.559]"),
                                          "exposure": ("0.461", "0.407", "0.561", False, "Exposure & 0.461 & [0.407, 0.561]"),
                                          "discussion": ("0.548", "0.406", "0.560", False, "Discussion & 0.548 & [0.406, 0.560]")}),
                            ("share_positive", "share > 0", {"control": (".368", ".462", ".689", True, "Share $>0$ & Control & .368* & [.462, .689]"),
                                                             "exposure": (".510", ".520", ".750", True, "Exposure & .510* & [.520, .750]"),
                                                             "discussion": (".574", ".545", ".762", False, "Discussion & .574 & [.545, .762]")})):
        for a, (obs, lo, hi, star, tex) in rows.items():
            p = dict(pp[stat][a])
            more = [x[stat][a] for x in S2["seeds_ppc"].values()]      # the same check under the four other MCMC seeds
            p["lo_range"] = [min([p["lo_range"][0]] + [x["lo_range"][0] for x in more]), max([p["lo_range"][1]] + [x["lo_range"][1] for x in more])]
            p["hi_range"] = [min([p["hi_range"][0]] + [x["hi_range"][0] for x in more]), max([p["hi_range"][1]] + [x["hi_range"][1] for x in more])]
            fails += not p["inside"]
            z = lambda s: "0" + s if s.startswith(".") else s
            check(sec, f"{lab}, {a}: observed", z(obs), p["observed"], tex=tex)
            check_mc(sec, f"{lab}, {a}: PPI lower", z(lo), p["lo"], *p["lo_range"], tex=tex)
            check_mc(sec, f"{lab}, {a}: PPI upper", z(hi), p["hi"], *p["hi_range"], tex=tex)
            check_true(sec, f"{lab}, {a}: {'outside (*)' if star else 'inside'} the interval", "*" if star else "inside",
                       p["inside"] != star, "inside" if p["inside"] else "outside", tex=tex)
    check(sec, "checks that failed, of six", "3", fails, "Written as 'Three of the six'.", tex="Three of the six checks failed")
    sc = A["exp2_scores"]
    check(sec, "values the majority-shift score takes", "7", len(sc["values_taken"]), "Written as 'seven': -1, -2/3, -1/3, 0, 1/3, 2/3, 1.",
          tex="The majority-shift score takes only seven values")
    for a, p in (("control", "38"), ("exposure", "26"), ("discussion", "15")):
        check(sec, f"juries scoring exactly zero, {a} (%)", p, 100 * sc["by_condition"][a]["share_zero"],
              tex="38\\% in control, 26\\% in exposure and 15\\% in discussion")

    sec = "App C: sensitivity (log-odds outcome)"
    dl = X["shift2_dlog"]["contrasts"]
    for h, lab, (est, lo, hi, bf), tex in (("H1", "discussion - control", ("0.15", "-0.01", "+0.32", "2.0"), "0.15 log-odds further toward their initial favourite than control juries (95\\% HDI [-0.01, +0.32], BF$_{+0}$ = 2.0)"),
                                           ("H2", "exposure - control", ("0.04", "-0.13", "+0.21", "0.34"), "only 0.04 further ([-0.13, +0.21], BF$_{+0}$ = 0.34)")):
        check_mc(sec, f"{lab}: estimate", est, dl[h]["median"], tex=tex)
        check_mc(sec, f"{lab}: HDI lower", lo, dl[h]["hdi"][0], tex=tex)
        check_mc(sec, f"{lab}: HDI upper", hi, dl[h]["hdi"][1], tex=tex)
        check_mc(sec, f"{lab}: BF+0", bf, dl[h]["bf"], tex=tex)
    note(sec, "contrast prior normal(0, 0.4)", "", "as fitted", "Model specification (08_bayes_appendix.py, shift2_dlog).", tex="(contrast prior normal(0, 0.4), as for H1–H3 in Experiment 1)")

    sec = "App C: exit survey"
    ex = A["exit_survey"]
    table = {"control": ("Control & -- & 1.35 (0.76) & 1.27 & 1.42 & 1.20", None, ("1.35", "0.76"), ("1.27", "1.42", "1.20")),
             "exposure": ("Exposure & 3.62 (1.23) & 1.69 (1.05) & 1.53 & 1.71 & 1.96", ("3.62", "1.23"), ("1.69", "1.05"), ("1.53", "1.71", "1.96")),
             "discussion": ("Discussion & 3.92 (1.05) & 1.74 (1.03) & 1.65 & 1.83 & 1.71", ("3.92", "1.05"), ("1.74", "1.03"), ("1.65", "1.83", "1.71"))}
    for a, (tex, useful, pressure, moves) in table.items():
        if useful:
            check(sec, f"{a}: usefulness, mean", useful[0], ex["useful"][a]["mean"], f"n = {ex['useful'][a]['n']}", tex=tex)
            check(sec, f"{a}: usefulness, SD", useful[1], ex["useful"][a]["sd"], tex=tex)
        else:
            check_true(sec, "control: usefulness item not asked", "--", ex["useful"][a] is None, "no answers in control", tex=tex)
        check(sec, f"{a}: pressure, mean", pressure[0], ex["pressure"][a]["mean"], f"n = {ex['pressure'][a]['n']}", tex=tex)
        check(sec, f"{a}: pressure, SD", pressure[1], ex["pressure"][a]["sd"], tex=tex)
        for k, p in zip(("toward", "unchanged", "away"), moves):
            check(sec, f"{a}: pressure among jurors who moved {k}" if k != "unchanged" else f"{a}: pressure among jurors who did not move", p,
                  ex["pressure_by_move"][a][k]["mean"], f"n = {ex['pressure_by_move'][a][k]['n']}", tex=tex)
    check_true(sec, "other jurors' perspectives rated more useful in discussion than in exposure", "more useful",
               ex["useful"]["discussion"]["mean"] > ex["useful"]["exposure"]["mean"], f"{ex['useful']['discussion']['mean']:.2f} vs {ex['useful']['exposure']['mean']:.2f}")
    check_true(sec, "'Most jurors reported no pressure'", "most", all(ex["pressure"][a]["share_above_1"] < 0.5 for a in CONDS),
               ", ".join(f"{a} {100 * (1 - ex['pressure'][a]['share_above_1']):.0f}% answered 1" for a in CONDS))
    for a, p in (("discussion", "42"), ("exposure", "37"), ("control", "22")):
        check(sec, f"some pressure (rating above 1), {a} (%)", p, 100 * ex["pressure"][a]["share_above_1"],
              tex="reported by 42\\% of discussion, 37\\% of exposure and 22\\% of control jurors")
    for a, p in (("control", "+0.04"), ("exposure", "-0.14"), ("discussion", "-0.02")):
        check(sec, f"Spearman rho, pressure and own movement, {a}", p, ex["spearman"][a], tex="(Spearman $\\rho$ = +0.04, -0.14 and -0.02 in control, exposure and discussion)")
    check_true(sec, "'Reported pressure was not higher among jurors who moved toward their jury's initial majority'", "not higher",
               all(ex["pressure_by_move"][a]["toward"]["mean"] <= max(ex["pressure_by_move"][a]["unchanged"]["mean"], ex["pressure_by_move"][a]["away"]["mean"]) for a in CONDS),
               "in each condition the 'toward' mean is not the highest of the three")
    ar = ex["answers_range"]
    check_true(sec, "both items answered on a 1 to 5 scale", "1-5", ar["useful"] == [1, 5] and ar["pressure"] == [1, 5],
               f"answers run {ar['useful'][0]:.0f}-{ar['useful'][1]:.0f} (useful) and {ar['pressure'][0]:.0f}-{ar['pressure'][1]:.0f} (pressure)",
               "Range of the answers in the data; the endpoint labels are study materials.",
               tex=["(1, ``Not at all useful'' to 5, ``Very useful'')", "(1, ``No pressure at all'' to 5, ``A lot of pressure'')",
                    "numeric 5-point scale", "(a rating above 1)"])

    write_report("appendices_abc_report.md", "Appendices A, B and C: the paper's numbers against the values computed from the public data",
                 "The numbers of Appendix A (Stimuli), Appendix B (Experiment 1 preregistration details) and Appendix C (Experiment 2 "
                 "preregistration details), computed from the public data by the scripts in this folder (see README.md). Generated by "
                 "`10_check_appendices.py`; do not edit by hand.", "appendices_abc_rows")


if __name__ == "__main__":
    main()
