#!/usr/bin/env python3
"""Appendix B, figure "fig-agg": accuracy of individuals, of the jury majority verdict and of the sign of the jury's
mean log-odds credence, Experiment 1 at the final timepoint, with 95% bootstrap intervals.

    python fig_agg.py      ->  figures/fig-agg.png, figures/fig-agg.pdf, results/fig_agg_numbers.md     (about 1 minute)

Three panels (individual accuracy, jury majority verdict correct, jury mean log-odds > 0), each split into all 12
transcripts / 6 easy (tiers 1-2) / 6 hard (tiers 3-4).

Juries: the 297 analysed juries. Point = the raw share. CI = 95% percentile bootstrap, 10,000 resamples of juries
within transcript, conditions resampled independently (individual accuracy = share of the resampled juries' jurors).

Triads from Recchia et al. (2026): end-of-debate credences of that study's judges of the same transcripts
(inputs/dc_debates_judgments.csv). Three judges are drawn with replacement from one order (A- or B-honest), orders
are averaged, then transcripts are averaged with equal weight; a judge at exactly 50% votes for either debater with
probability 1/2. Triad accuracies are computed exactly (all n^3 ordered triples). CI = 95% percentile bootstrap,
10,000 resamples of judges within transcript x order.

Both CIs condition on the transcripts: they show sampling variability of juries/judges, not of transcripts.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.lines import Line2D

import common as C

CONDS = C.CONDS
# Condition colours as in Figure 2; triads in neutral grey. Exposure and discussion are close under protanopia, so
# each series also has its own marker shape.
SERIES = {"control": ("Control", "#3B2A8F", "o"), "exposure": ("Exposure", "#B85400", "s"),
          "discussion": ("Discussion", "#1E7B34", "^"), "triads": ("Triads, Recchia et al. (2026)", "#6E6E6E", "D")}
SUBSETS = {"All debates": C.EASY + C.HARD, "Easy only": C.EASY, "Hard only": C.HARD}
MEASURES = {"individual": "Individual accuracy", "majority": "Majority verdict correct", "mean_rule": "Mean log-odds > 0"}
SEED, N_BOOT = 20261202, 10_000

installed = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Arial", "Liberation Sans") if f in installed), "DejaVu Sans")
plt.rcParams.update({"font.family": FONT, "font.size": 8, "pdf.fonttype": 42,
                     "axes.edgecolor": "#555555", "axes.linewidth": 0.6,
                     "xtick.color": "#333333", "ytick.color": "#333333"})


# ------------------------------------------------------------------ juries

def jury_stats():
    """Per analysed jury of Experiment 1: majority correct, mean log-odds > 0, jurors' correct T2 votes and juror count."""
    _, J = C.analysed("exp1")
    J = J.sort_values("jury").reset_index(drop=True)
    return pd.DataFrame(dict(jury=J["jury"], condition=J["condition"], transcript=J["transcript"],
                             maj=J["maj2"].astype(float), mean=(J["mean_L2"] > 0).astype(float),
                             ind_k=J["n_correct2"].astype(float), ind_n=3.0))


def jury_cell(d, rng):
    """Point and bootstrap draws for one condition x subset, resampling juries within transcript."""
    cols = ["maj", "mean", "ind_k", "ind_n"]
    tot = np.zeros((N_BOOT, 4))
    for _, g in d.groupby("transcript"):
        X = g[cols].to_numpy()
        idx = rng.integers(0, len(X), size=(N_BOOT, len(X)))
        tot += X[idx].sum(1)
    n = len(d)
    point = dict(individual=d["ind_k"].sum() / d["ind_n"].sum(), majority=d["maj"].mean(), mean_rule=d["mean"].mean())
    boot = dict(individual=tot[:, 2] / tot[:, 3], majority=tot[:, 0] / n, mean_rule=tot[:, 1] / n)
    return point, boot, f"{n} juries"


def dc_debates_pools():
    """The DC-Debates judges of the 12 transcripts used here, with log-odds of their end-of-debate credence."""
    q = pd.read_csv(C.INPUTS / "dc_debates_judgments.csv", encoding="utf-8")
    q["transcript"] = q["debate_id"].map(lambda t: str(int(t)).zfill(2))
    q = q[q["transcript"].isin(C.EASY + C.HARD)].copy()
    c = q["section_4_credence_in_correct_answer"].clip(0.01, 0.99)
    q["L"] = np.log(c / (1 - c))
    q["at_50"] = q["section_4_credence_in_correct_answer"] == 0.5
    return q


# ------------------------------------------------------------------ triads

def triad_exact(L, v):
    """Exact triad accuracies for one transcript x order. L: log-odds; v: per-judge vote-correct probability
    (1, 0, or 1/2 for a judge at 50%). Three judges drawn uniformly with replacement."""
    p = v.mean()
    maj = p ** 3 + 3 * p ** 2 * (1 - p)
    Ls = np.sort(L)
    pair = (L[:, None] + L[None, :]).ravel()
    above = len(Ls) - np.searchsorted(Ls, -pair, side="right")     # count k with L_k > -(L_i + L_j)
    return dict(individual=p, majority=maj, mean_rule=above.sum() / len(L) ** 3)


def triad_groups(q):
    out = {}
    for t, g in q.groupby("transcript"):
        out[t] = [(o["L"].to_numpy(), np.where(o["at_50"].to_numpy(), 0.5, (o["L"] > 0).astype(float).to_numpy()))
                  for _, o in g.groupby("correct_debater")]
    return out


def triad_transcript(groups):
    r = [triad_exact(L, v) for L, v in groups]
    return {k: float(np.mean([x[k] for x in r])) for k in MEASURES}


def triad_boot(groups, rng):
    """N_BOOT bootstrap values per measure for one transcript (judges resampled within order)."""
    acc = {k: np.zeros(N_BOOT) for k in MEASURES}
    for L, v in groups:
        n = len(L)
        for b in range(N_BOOT):
            i = rng.integers(0, n, size=n)
            r = triad_exact(L[i], v[i])
            for k in MEASURES:
                acc[k][b] += r[k] / len(groups)
    return acc


# ------------------------------------------------------------------ main

def ci(x):
    return np.percentile(x, [2.5, 97.5])


def main():
    rng = np.random.default_rng(SEED)
    d = jury_stats()
    R = {}                                   # (series, subset) -> dict(n, measure -> (point, lo, hi))
    for c in CONDS:
        for s, trs in SUBSETS.items():
            point, boot, n = jury_cell(d[(d["condition"] == c) & d["transcript"].isin(trs)], rng)
            R[(c, s)] = dict(n=n, **{k: (point[k], *ci(boot[k])) for k in MEASURES})

    q = dc_debates_pools()
    G = triad_groups(q)
    tp = {t: triad_transcript(g) for t, g in G.items()}
    tb = {t: triad_boot(g, rng) for t, g in G.items()}
    for s, trs in SUBSETS.items():
        n = int(q["transcript"].isin(trs).sum())
        R[("triads", s)] = dict(n=f"{n} judges", **{
            k: (np.mean([tp[t][k] for t in trs]), *ci(np.mean([tb[t][k] for t in trs], axis=0))) for k in MEASURES})

    # ---- figure
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.5), sharey=True)
    offsets = dict(zip(SERIES, np.linspace(-0.27, 0.27, len(SERIES))))
    for ax, (m, title) in zip(axes, MEASURES.items()):
        ax.axhline(0.5, color="#999999", lw=0.6, ls=(0, (3, 3)), zorder=0)
        for j, s in enumerate(SUBSETS):
            if j:
                ax.axvline(j - 0.5, color="#E3E3E3", lw=0.6, zorder=0)
            for key, (_, col, mk) in SERIES.items():
                pt, lo, hi = R[(key, s)][m]
                x = j + offsets[key]
                ax.plot([x, x], [lo, hi], color=col, lw=1.0, solid_capstyle="butt", zorder=2)
                ax.plot(x, pt, marker=mk, ms=4.2, color=col, mec="white", mew=0.6, ls="none", zorder=3)
        ax.set_title(title, fontsize=8.5, pad=4)
        ax.set_xticks(range(len(SUBSETS)), list(SUBSETS))
        ax.tick_params(axis="x", length=0, pad=4)
        ax.tick_params(axis="y", length=2.5, width=0.6)
        ax.set_xlim(-0.5, len(SUBSETS) - 0.5)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    axes[0].set_ylim(0.2, 1.0)
    axes[0].set_yticks(np.arange(0.2, 1.01, 0.2))
    axes[0].set_ylabel("Proportion correct (final timepoint)")
    handles = [Line2D([], [], marker=mk, color=col, mec="white", mew=0.6, ms=6, ls="none", label=lab)
               for lab, col, mk in SERIES.values()]
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0),
               handlelength=1.0, columnspacing=1.8)
    fig.tight_layout(rect=(0, 0, 1, 0.91), w_pad=1.2)
    C.FIGURES.mkdir(exist_ok=True)
    fig.savefig(C.FIGURES / "fig-agg.pdf")
    fig.savefig(C.FIGURES / "fig-agg.png", dpi=300)

    # ---- numbers
    lines = ["# Figure fig-agg: plotted numbers\n",
             "Generated by `fig_agg.py`. Point [95% percentile bootstrap CI]; see the script docstring for the method.\n",
             "| series | subset | n | individual | majority | mean log-odds > 0 |", "|---|---|---|---|---|---|"]
    for key, (lab, _, _) in SERIES.items():
        for s in SUBSETS:
            r = R[(key, s)]
            cells = " | ".join(f"{r[m][0]:.3f} [{r[m][1]:.3f}, {r[m][2]:.3f}]" for m in MEASURES)
            lines.append(f"| {lab} | {s} | {r['n']} | {cells} |")
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "fig_agg_numbers.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("wrote figures/fig-agg.pdf, figures/fig-agg.png, results/fig_agg_numbers.md")


if __name__ == "__main__":
    main()
