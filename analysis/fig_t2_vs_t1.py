#!/usr/bin/env python3
"""Appendix B, figure "fig-t2-vs-t1": each Experiment 1 jury's mean log-odds credence in the correct debater at T2
against T1, by condition, on the raw scale (left) and as ranks (right). A model-free look at the H1-H3 data.

    python fig_t2_vs_t1.py      ->  figures/fig-t2-vs-t1.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import rankdata

import common as C

COLORS = {"control": "#2a78d6", "exposure": "#eb6834", "discussion": "#1baf7a"}


def main():
    _, J = C.analysed("exp1")
    fig, axs = plt.subplots(1, 2, figsize=(11, 5.2))
    r1, r2 = rankdata(J["mean_L1"]), rankdata(J["mean_L2"])
    for ax, (x, y, lab) in zip(axs, [(J["mean_L1"], J["mean_L2"], "jury mean log-odds"),
                                     (pd.Series(r1, index=J.index), pd.Series(r2, index=J.index), "rank")]):
        lo, hi = min(x.min(), y.min()), max(x.max(), y.max())
        pad = 0.05 * (hi - lo)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color="#b5b3ab", lw=1, zorder=1)
        if lab != "rank":
            ax.axhline(0, color="#d6d4cc", lw=0.8, zorder=0)
            ax.axvline(0, color="#d6d4cc", lw=0.8, zorder=0)
        for a in C.CONDS:
            m = J["condition"] == a
            ax.scatter(x[m], y[m], s=30, color=COLORS[a], edgecolor="white", linewidth=1, label=a, zorder=3)
        ax.set_xlabel(f"T1 {lab}")
        ax.set_ylabel(f"T2 {lab}")
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_title("Raw logit scale (above the line = moved toward correct)" if lab != "rank" else f"Ranks ({len(J)} juries)",
                     fontsize=10, loc="left", color="#52514e")
    axs[0].legend(frameon=False, loc="upper left")
    fig.suptitle("Jury mean credence in the correct debater, T2 against T1", x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    C.FIGURES.mkdir(exist_ok=True)
    fig.savefig(C.FIGURES / "fig-t2-vs-t1.png", dpi=150)
    print("wrote figures/fig-t2-vs-t1.png")


if __name__ == "__main__":
    main()
