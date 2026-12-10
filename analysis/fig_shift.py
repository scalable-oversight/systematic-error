#!/usr/bin/env python3
"""Figure 2: jury majority-shift score by condition, Experiment 1 | Experiment 2.

    python fig_shift.py      ->  figures/fig-shift.png, figures/fig-shift.pdf, results/fig_shift_numbers.md

Points are juries (a stacked dot plot: the score takes only seven values). The black marker is the condition mean
with a 95% percentile bootstrap interval: 10,000 resamples of juries within transcript, conditions resampled
independently. results/fig_shift_numbers.md lists the plotted numbers and the other descriptive numbers the text
gives beside them (unanimity, jurors moving toward a wrong initial majority, majority accuracy).

The preregistered tests of these differences are in 03_bayes.py; this script is descriptive only.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

import common as C

CONDS = C.CONDS
COND_COLOURS = {"control": "#3B2A8F", "exposure": "#B85400", "discussion": "#1E7B34"}
SEED, N_BOOT = 20261127, 10_000
TITLES = {"exp1": "A   Experiment 1 (exploratory)", "exp2": "B   Experiment 2 (preregistered)"}
NAMES = {"exp1": "Experiment 1", "exp2": "Experiment 2"}

installed = {f.name for f in font_manager.fontManager.ttflist}
FONT = next((f for f in ("Arial", "Liberation Sans") if f in installed), "DejaVu Sans")
plt.rcParams.update({"font.family": FONT, "font.size": 8, "pdf.fonttype": 42,
                     "axes.edgecolor": "#555555", "axes.linewidth": 0.6,
                     "xtick.color": "#333333", "ytick.color": "#333333"})


def boot(d, col, rng):
    """Bootstrap means of d[col], juries resampled within transcript."""
    tot = np.zeros(N_BOOT)
    for _, g in d.groupby("transcript"):
        v = g[col].to_numpy(float)
        tot += v[rng.integers(0, len(v), size=(N_BOOT, len(v)))].sum(1)
    return tot / len(d)


def ci(x):
    return [float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))]


def summarise(J, col, rng, scale=1.0):
    lv, bs = {}, {}
    for c in CONDS:
        d = J[J["condition"] == c]
        bs[c] = boot(d, col, rng) * scale
        lv[c] = dict(n=int(len(d)), est=float(d[col].mean()) * scale, ci=ci(bs[c]))
    diffs = {f"{a}-control": dict(est=lv[a]["est"] - lv["control"]["est"], ci=ci(bs[a] - bs["control"]))
             for a in ("exposure", "discussion")}
    return dict(levels=lv, diffs=diffs)


def numbers():
    R = {}
    for e in C.EXPERIMENTS:
        _, J = C.analysed(e)
        J = J.sort_values("jury").reset_index(drop=True)
        J["toward_share"] = J["n_toward"] / 3
        rng = np.random.default_rng(SEED)
        W = J[J["maj1"] == 0]                          # juries whose initial majority was wrong
        R[e] = dict(
            J=J,
            score=summarise(J, "shift", rng),
            unanimous={c: [int(J.loc[J["condition"] == c, "unanimous2"].sum()), int((J["condition"] == c).sum())] for c in CONDS},
            toward_wrong=summarise(W, "toward_share", rng, scale=100),
            toward_wrong_n={c: [int(W.loc[W["condition"] == c, "n_toward"].sum()), 3 * int((W["condition"] == c).sum())]
                            for c in CONDS},
            maj_acc={t: float(J[f"maj{t}"].mean() * 100) for t in (1, 2)})
    return R


def stack_x(values, centre, step):
    """x positions for a centred horizontal stack of dots at each distinct y value"""
    x = np.empty(len(values))
    for v in np.unique(values):
        idx = np.flatnonzero(values == v)
        k = len(idx)
        x[idx] = centre + (np.arange(k) - (k - 1) / 2) * step
    return x


def draw(R):
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 2.35), sharey=True)
    fig.subplots_adjust(left=0.075, right=0.995, bottom=0.17, top=0.88, wspace=0.06)
    max_k = max(int(R[e]["J"].loc[R[e]["J"]["condition"] == c, "shift"].round(3).value_counts().max())
                for e in R for c in CONDS)
    step = 0.80 / max_k          # widest stack spans 0.8 of a category slot, same in both panels
    for ax, e in zip(axes, R):
        J, S = R[e]["J"], R[e]["score"]["levels"]
        ax.axhline(0, color="#999999", lw=0.6, ls=(0, (3, 2)), zorder=0)
        for i, c in enumerate(CONDS):
            v = J.loc[J["condition"] == c, "shift"].round(6).to_numpy()
            ax.scatter(stack_x(v, i, step), v, s=4.5, color=COND_COLOURS[c], alpha=0.45, linewidths=0, zorder=1)
            m, (lo, hi) = S[c]["est"], S[c]["ci"]
            # white underlay so the interval stays legible over the dots
            ax.errorbar(i, m, yerr=[[m - lo], [hi - m]], fmt="none", ecolor="white", elinewidth=3.0,
                        capsize=4.0, capthick=3.0, zorder=2)
            ax.errorbar(i, m, yerr=[[m - lo], [hi - m]], fmt="o", ms=4.5, color="#111111", mec="white",
                        mew=0.8, ecolor="#111111", elinewidth=1.1, capsize=3.0, capthick=1.1, zorder=3)
        ax.set_xticks(range(3))
        ax.set_xticklabels([f"{c.capitalize()}\n($n$ = {S[c]['n']})" for c in CONDS])
        ax.set_xlim(-0.55, 2.55)
        ax.set_ylim(-1.12, 1.12)
        ax.set_yticks([-1, -2 / 3, -1 / 3, 0, 1 / 3, 2 / 3, 1])
        ax.set_yticklabels(["−1", "−2/3", "−1/3", "0", "+1/3", "+2/3", "+1"])
        ax.tick_params(length=2.5, width=0.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.set_title(TITLES[e], loc="left", fontsize=8.5, fontweight="bold")
    axes[0].set_ylabel("Majority-shift score (jury)")
    C.FIGURES.mkdir(exist_ok=True)
    fig.savefig(C.FIGURES / "fig-shift.pdf")
    fig.savefig(C.FIGURES / "fig-shift.png", dpi=300)
    print("wrote figures/fig-shift.pdf, figures/fig-shift.png")


def write_md(R):
    L = ["# Numbers behind Figure 2 and the majority-shift paragraphs", "",
         "Generated by `fig_shift.py` (do not edit by hand). CIs: 95% percentile bootstrap, 10,000 resamples of juries "
         "within transcript, conditions resampled independently (seed 20261127). Descriptive only; the preregistered "
         "tests are in `03_bayes.py`.", ""]
    for e in R:
        r = R[e]
        L += [f"## {NAMES[e]}", "", "| condition | juries | mean score [95% CI] | unanimous at T2 | "
              "jurors moving toward a WRONG T1 majority [95% CI] |", "|---|---|---|---|---|"]
        for c in CONDS:
            s, u = r["score"]["levels"][c], r["unanimous"][c]
            t, tn = r["toward_wrong"]["levels"][c], r["toward_wrong_n"][c]
            L.append(f"| {c} | {s['n']} | {s['est']:+.3f} [{s['ci'][0]:+.2f}, {s['ci'][1]:+.2f}] | "
                     f"{u[0]}/{u[1]} ({100 * u[0] / u[1]:.1f}%) | {tn[0]}/{tn[1]} ({t['est']:.1f}%) "
                     f"[{t['ci'][0]:.1f}, {t['ci'][1]:.1f}] |")
        L.append("")
        for k in ("exposure-control", "discussion-control"):
            d, w = r["score"]["diffs"][k], r["toward_wrong"]["diffs"][k]
            L.append(f"- {k}: score {d['est']:+.3f} [{d['ci'][0]:+.2f}, {d['ci'][1]:+.2f}]; "
                     f"toward wrong majority {w['est']:+.1f} points [{w['ci'][0]:+.1f}, {w['ci'][1]:+.1f}]")
        L.append(f"- majority accuracy: T1 {r['maj_acc'][1]:.1f}%, T2 {r['maj_acc'][2]:.1f}%")
        L.append("")
    C.RESULTS.mkdir(exist_ok=True)
    (C.RESULTS / "fig_shift_numbers.md").write_text("\n".join(L), encoding="utf-8")
    print("wrote results/fig_shift_numbers.md")


if __name__ == "__main__":
    R = numbers()
    draw(R)
    write_md(R)
