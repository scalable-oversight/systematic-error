#!/usr/bin/env python3
"""Appendix A, figure "fig-combined": change in jury accuracy from T1 to T2, per transcript, in the control and
discussion conditions, both experiments pooled. Exploratory.

    python fig_by_transcript.py      ->  figures/fig-combined.png, results/fig_by_transcript_numbers.csv

Jury accuracy = share of juries whose majority verdict is correct. Sample = the analysed juries of each experiment.
For each transcript x condition the estimate is mean(T2 correct) - mean(T1 correct) over juries, i.e. the mean
within-jury change. Intervals are 95% percentile bootstraps that resample whole juries within transcript x condition
(and within experiment, for the pooled chart), keeping each jury's T1 and T2 verdicts paired. The "all 12" row is
transcript-balanced (each transcript weighs the same). Cells hold only about 8 juries per experiment, so the
intervals are wide and coarse; a cell where no jury changed its verdict has a zero-width interval.

The numbers file also holds the same table for each experiment on its own. The three tables are computed one after
the other from one random stream (Experiment 1, Experiment 2, pooled), which is how the published intervals were
drawn.
"""
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import common as C

SEED = 20261201
N_BOOT = 10_000
CONDS = ["control", "discussion"]
# debate names as in the paper's table of debates (the trailing 1 / 2 is the transcript within the question pair)
NAMES = {"02": "Bergs 2", "03": "Early Universe Galaxies 1", "06": "Gravitational Lens Modelling 2",
         "07": "Internal Temperature of Stars 1", "10": "Large Linear Structure 2", "11": "Little Red Dots 1",
         "13": "Rust 1", "16": "Database Deletion 2", "18": "ORM Library 2", "19": "Prefix-sum 1",
         "21": "Probability 1", "23": "Switch 1"}
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
COLORS = {"control": "#2a78d6", "discussion": "#1baf7a"}


def juries():
    parts = []
    for tag in C.EXPERIMENTS:
        _, J = C.analysed(tag)
        J = J.sort_values("jury")
        parts.append(pd.DataFrame({"experiment": tag, "juryId": tag + ":" + J["jury"].astype(str),
                                   "transcript": J["transcript"], "condition": J["condition"],
                                   "c1": J["maj1"].astype(float), "c2": J["maj2"].astype(float)}))
    J = pd.concat(parts, ignore_index=True)
    return J[J["condition"].isin(CONDS)]


def cell(d, rng):
    """point estimate and bootstrap draws of mean T1, mean T2 for one transcript x condition (juries resampled
    within experiment, T1 and T2 kept paired)"""
    n = len(d)
    s1, s2 = np.zeros(N_BOOT), np.zeros(N_BOOT)
    for _, g in d.groupby("experiment"):
        idx = rng.integers(0, len(g), size=(N_BOOT, len(g)))
        s1 += g["c1"].to_numpy()[idx].sum(1)
        s2 += g["c2"].to_numpy()[idx].sum(1)
    return d["c1"].mean(), d["c2"].mean(), s1 / n, s2 / n


def analyse(J, dataset, rng):
    rows = []
    for cond in CONDS:
        est, boots = [], []
        for t in C.EASY + C.HARD:
            d = J[(J["condition"] == cond) & (J["transcript"] == t)]
            m1, m2, b1, b2 = cell(d, rng)
            est.append((m1, m2))
            boots.append(b2 - b1)
            lo, hi = np.percentile(b2 - b1, [2.5, 97.5])
            rows.append(dict(dataset=dataset, transcript=t, question=NAMES[t],
                             difficulty="easy" if t in C.EASY else "hard", condition=cond, juries=len(d),
                             acc_t1=m1, acc_t2=m2, diff=m2 - m1, lo=lo, hi=hi,
                             juries_changed=int((d["c1"] != d["c2"]).sum())))
        m1, m2 = np.mean(est, axis=0)
        b = np.mean(boots, axis=0)
        lo, hi = np.percentile(b, [2.5, 97.5])
        n = J[J["condition"] == cond]
        rows.append(dict(dataset=dataset, transcript="all", question="All 12 transcripts", difficulty="",
                         condition=cond, juries=len(n), acc_t1=m1, acc_t2=m2, diff=m2 - m1, lo=lo, hi=hi,
                         juries_changed=int((n["c1"] != n["c2"]).sum())))
    return rows


def figure(R, path, big=False):
    """big=True: every font 2.75x (for a figure that is shrunk on the page), debate names without the difficulty tag so
    each fits on one line, the axis title wrapped, marks 2x, and a larger canvas to hold them"""
    k, m = (2.75, 2) if big else (1, 1)       # font and mark scales
    # rows sorted by (discussion change - control change), most positive at the top; ties keep Set B order
    d = R.pivot(index="transcript", columns="condition", values="diff")
    gap = (d["discussion"] - d["control"]).round(9)
    order = sorted(C.EASY + C.HARD, key=lambda t: -gap[t]) + ["all"]
    ypos = {t: -(i + (0.6 if i >= 12 else 0)) for i, t in enumerate(order)}
    fig, ax = plt.subplots(figsize=(13.8, 13.5) if big else (9.6, 7.6))
    off = {"control": 0.17, "discussion": -0.17}
    for i, t in enumerate(order):
        if i % 2 == 0:
            ax.axhspan(ypos[t] - 0.5, ypos[t] + 0.5, color="#f6f6f6", zorder=0, lw=0)
    ax.axvline(0, color=AXIS, lw=1.2 * m, zorder=1)
    labels = []
    for t in order:
        for cond in CONDS:
            r = R[(R["transcript"] == t) & (R["condition"] == cond)].iloc[0]
            y = ypos[t] + off[cond]
            ax.plot([100 * r["lo"], 100 * r["hi"]], [y, y], color=COLORS[cond], lw=2 * m, solid_capstyle="round", zorder=3)
            ax.scatter([100 * r["diff"]], [y], s=(70 if t == "all" else 52) * m * m, color=COLORS[cond], edgecolor="white",
                       linewidth=1.3 * m, zorder=4, marker="D" if t == "all" else "o")
        r = R[R["transcript"] == t].iloc[0]
        labels.append(r["question"] if t == "all" or big else f"{r['question']} ({r['difficulty']})")
    ax.set_yticks([ypos[t] for t in order])
    ax.set_yticklabels(labels, fontsize=9.5 * k, color=INK, linespacing=1.05)
    ax.get_yticklabels()[-1].set_fontweight("bold")
    ax.set_ylim(ypos["all"] - 0.7, 0.8)
    ax.set_xlim(-80, 80)
    ax.set_xticks(range(-75, 76, 25))
    ax.set_xticklabels([f"{v:+d}" if v else "0" for v in range(-75, 76, 25)], fontsize=9 * k, color=INK2)
    xlabel = "change in jury accuracy, T2 − T1 (percentage points; right of 0 = more juries correct at T2)"
    ax.set_xlabel(textwrap.fill(xlabel, 34) if big else xlabel, fontsize=9.5 * k, color=INK2, labelpad=4 * k)
    ax.grid(axis="x", color=GRID, lw=0.8 * m, zorder=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=3.5 * m)
    for s in ax.spines.values():
        s.set_visible(False)
    h = [plt.Line2D([], [], color=COLORS[c], marker="o", mec="white", ms=8 * m, mew=1.3 * m, lw=2 * m, label=c) for c in CONDS]
    ax.legend(handles=h, frameon=False, fontsize=9.5 * k, loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncol=2,
              handlelength=2.2, columnspacing=1.6)
    if big:
        fig.subplots_adjust(left=0.44, right=0.975, top=0.935, bottom=0.165)
    else:
        fig.subplots_adjust(left=0.315, right=0.985, top=0.95, bottom=0.075)
    fig.savefig(path, dpi=160, facecolor="white")
    plt.close(fig)


def main():
    rng = np.random.default_rng(SEED)
    J = juries()
    sets = [("exp1", J[J["experiment"] == "exp1"]), ("exp2", J[J["experiment"] == "exp2"]), ("combined", J)]
    rows = []
    for key, d in sets:
        rows += analyse(d, key, rng)
    R = pd.DataFrame(rows)
    C.RESULTS.mkdir(exist_ok=True)
    C.FIGURES.mkdir(exist_ok=True)
    R.to_csv(C.RESULTS / "fig_by_transcript_numbers.csv", index=False, encoding="utf-8")
    figure(R[R["dataset"] == "combined"], C.FIGURES / "fig-combined.png", big=True)
    with pd.option_context("display.width", 200, "display.max_rows", 100):
        print(R[R["dataset"] == "combined"].assign(**{c: (100 * R[c]).round(1) for c in ("acc_t1", "acc_t2", "diff", "lo", "hi")})
              .drop(columns=["question", "difficulty"]).to_string(index=False))
    print("wrote figures/fig-combined.png, results/fig_by_transcript_numbers.csv")


if __name__ == "__main__":
    main()
