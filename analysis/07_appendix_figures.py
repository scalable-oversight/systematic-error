#!/usr/bin/env python3
"""The figures of Appendix D ("Other exploratory findings"), drawn from the tables of appendix_data.py into figures/,
under the file names the paper uses.

Points are means with debate x experiment differences removed (the accuracy-over-time figure and the
majority-versus-juror figure: raw means); bars are 95% intervals clustered by jury. In the domain-knowledge figure
the probability puzzle is left out, as in the text; in the movement figure "moved" means any change in credence.

    python 07_appendix_figures.py      ->  figures/fig01-...png to fig24-...png, figures/scatter-t0-t1-credence.png
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import appendix_data as A  # noqa: E402

OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
SEED = 20261117                                   # seed of the scatter plot's jitter

INK, INK2, MUTED, GRIDC, AXISC = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
COLORS = ["#2a78d6", "#eb6834", "#1baf7a"]        # categorical order (blue, orange, green)
MARKERS = ["o", "s", "^"]
RAMP = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]   # rated level 0-3: ordinal one-hue ramp
MARK4 = ["o", "s", "^", "D"]
SC = 1.3                                           # font scale


def style(scale=SC):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9 * scale, "axes.edgecolor": AXISC, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRIDC, "grid.linewidth": 0.8, "axes.axisbelow": True,
                         "legend.fontsize": 8 * scale, "axes.titlesize": 9.5 * scale, "savefig.facecolor": "white",
                         "figure.facecolor": "white", "pdf.fonttype": 42})


def title(ax, text):
    ax.set_title(text, loc="left", fontsize=9.5 * SC, color=INK, pad=6)


def series_plot(ax, k_total, i, xs, pts, color, marker, label, ls="-", hollow=False, lw=2.0):
    x = np.arange(len(xs)) + (i - (k_total - 1) / 2) * 0.07
    m = np.array([p[0] for p in pts]); lo = np.array([p[1] for p in pts]); hi = np.array([p[2] for p in pts])
    ax.errorbar(x, m, yerr=[m - lo, hi - m], color=color, ls="none", elinewidth=1.2, alpha=0.4 if hollow else 0.75, zorder=2)
    ax.plot(x, m, color=color, ls=ls, lw=lw, marker=marker, ms=7.5, mfc="white" if hollow else color,
            mec=color if hollow else "white", mew=1.3 if hollow else 1.0, label=label, zorder=2.5 if hollow else 3)


def axes_x(ax, xs, hline=None):
    if hline is not None:
        ax.axhline(hline, color=AXISC, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.set_xticks(range(len(xs))); ax.set_xticklabels(xs); ax.set_xlim(-0.35, len(xs) - 0.65); ax.tick_params(length=0)


def by_group(sub, y, masks, raw=False):
    """per group: (mean, lo, hi) of y; debate x experiment differences removed unless raw"""
    d = sub[sub[y].notna()]
    a = d[y] if raw else A.adjusted(d, y)
    return [A.mci(a[m(d).fillna(False).astype(bool)], d.jury[m(d).fillna(False).astype(bool)]) for m in masks]


def by_time(sub, cols, mask, raw=False):
    """per time column: (mean, lo, hi) for the judges selected by mask"""
    out = []
    for y in cols:
        d = sub[sub[y].notna()]
        a = d[y] if raw else A.adjusted(d, y)
        m = mask(d).fillna(False).astype(bool)
        out.append(A.mci(a[m], d.jury[m]))
    return out


def save(fig, name):
    fig.savefig(OUT / name, dpi=200); plt.close(fig)
    print("wrote", name)


def legend_below(fig, ax, ncol=1, fontsize=None):
    """legend under the plot (larger fonts would make an in-plot legend cover data); then lay out around it"""
    h, l = ax.get_legend_handles_labels()
    rows = -(-len(h) // ncol)
    fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=ncol, frameon=False, handlelength=2.2, columnspacing=1.2,
               fontsize=fontsize or 8 * SC)
    fig.tight_layout(rect=(0, (0.085 * rows + 0.02) * 3.3 / fig.get_figheight(), 1, 1))


def shared_ylim(axes):
    lo = min(a.get_ylim()[0] for a in axes); hi = max(a.get_ylim()[1] for a in axes)
    for a in axes: a.set_ylim(lo, hi)


D, H, J = A.judges(), A.stage(), A.jury_table()
C3 = D[D.acc_T0.notna() & D.acc_T1.notna() & D.acc_T2.notna()]          # judges with all three answers
TIME = ["T0", "T1", "T2"]; TCOLS = ["acc_T0", "acc_T1", "acc_T2"]
EASY = lambda d: ~d.hard
HARDM = lambda d: d.hard
style()

# ---- accuracy over time, by debate label, E1 / E2 / pooled (raw means) ---------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.9), sharey=True)
for ax, (lab, m) in zip(axes, [("Experiment 1", C3.exp == "e1"), ("Experiment 2", C3.exp == "e2"), ("Pooled", pd.Series(True, index=C3.index))]):
    sub = C3[m]
    for i, (sl, mk, c) in enumerate([("All debates", lambda d: pd.Series(True, index=d.index), 0), ("Easy", EASY, 2), ("Hard", HARDM, 1)]):
        series_plot(ax, 3, i, TIME, by_time(sub, TCOLS, mk, raw=True), COLORS[c], MARKERS[c], sl)
    axes_x(ax, TIME, 50); title(ax, lab)
axes[0].set_ylabel("Accuracy (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.005, 0.995), ncol=3, frameon=False, handlelength=2.4, columnspacing=1.8)
fig.tight_layout(rect=(0, 0, 1, 0.9))
save(fig, "fig01-accuracy-over-time.png")

# ---- later credence by T0 band ---------------------------------------------------------------------------------
BANDS = [("0–24", lambda d: d.cred_T0 < 25), ("25–49", lambda d: (d.cred_T0 >= 25) & (d.cred_T0 < 50)), ("50", lambda d: d.cred_T0 == 50),
         ("51–75", lambda d: (d.cred_T0 > 50) & (d.cred_T0 <= 75)), ("76–100", lambda d: d.cred_T0 > 75)]
sub = D[D.cred_T0.notna()]
fig, ax = plt.subplots(figsize=(3.9, 4.3))
for i, (lab, y, c, ls) in enumerate([("T1 credence", "cred_T1", COLORS[0], "-"), ("T2 credence", "cred_T2", COLORS[1], "-"),
                                     ("T0 credence (reference)", "cred_T0", MUTED, (0, (4, 3)))]):
    series_plot(ax, 3, i, [b for b, _ in BANDS], by_group(sub, y, [m for _, m in BANDS]), c, MARKERS[i] if i < 2 else "D", lab, ls=ls)
axes_x(ax, [b for b, _ in BANDS], 50)
ax.set_ylabel("Credence on the\ncorrect debater"); ax.set_xlabel("Credence on the correct debater\nat T0 (band)")
legend_below(fig, ax, ncol=1); save(fig, "fig02-credence-by-t0--all-pooled.png")

# ---- T0 vs T1 credence scatter (fonts x1.5; no title, footnote, corner labels or axis-title parentheticals) ----
style(1.5)
TOL, LO, HI, JIT = 3, -2, 102, 0.9
d = D[D.cred_T0.notna() & D.cred_T1.notna()]
rng = np.random.default_rng(SEED)
fig, ax = plt.subplots(figsize=(6.4, 6.4))
ax.plot([LO, HI], [LO, HI], color=AXISC, lw=1, zorder=1)
ax.axhline(50, color=MUTED, lw=0.8, ls=(0, (3, 3)), zorder=1); ax.axvline(50, color=MUTED, lw=0.8, ls=(0, (3, 3)), zorder=1)
ax.scatter(d.cred_T0 + rng.uniform(-JIT, JIT, len(d)), d.cred_T1 + rng.uniform(-JIT, JIT, len(d)), s=13, marker="o", color=COLORS[0], alpha=0.5, lw=0, zorder=3)
ax.set_xlim(LO, HI); ax.set_ylim(LO, HI); ax.set_aspect("equal"); ax.grid(False)
ax.set_xticks(range(0, 101, 20)); ax.set_yticks(range(0, 101, 20))
ax.set_xlabel("T0 credence on the correct debater"); ax.set_ylabel("T1 credence on the correct debater")
fig.tight_layout(); save(fig, "scatter-t0-t1-credence.png")
style()

# ---- exactly the same credence, by confidence --------------------------------------------------------------------
CB = [("1–10", lambda c: (c > 0) & (c <= 10)), ("11–20", lambda c: (c > 10) & (c <= 20)), ("21–30", lambda c: (c > 20) & (c <= 30)),
      ("31–40", lambda c: (c > 30) & (c <= 40)), ("41–50", lambda c: c > 40)]
D["same01"] = np.where(D.cred_T0.notna() & D.cred_T1.notna() & (D.cred_T0 != 50), 100.0 * (D.cred_T1 == D.cred_T0), np.nan)
D["same12"] = np.where(D.cred_T1.notna() & D.cred_T2.notna(), 100.0 * (D.cred_T2 == D.cred_T1), np.nan)
fig, ax = plt.subplots(figsize=(3.9, 4.0))
for i, (lab, y, cc) in enumerate([("Same credence at T1, by T0 confidence", "same01", "conf_T0"), ("Same credence at T2, by T1 confidence", "same12", "conf_T1")]):
    series_plot(ax, 2, i, [b for b, _ in CB], by_group(D, y, [(lambda f, cc=cc: lambda d: f(d[cc]))(f) for _, f in CB]), COLORS[i], MARKERS[i], lab)
axes_x(ax, [b for b, _ in CB])
ax.set_ylim(0, 100); ax.set_ylabel("Share of judges retaining\nsame credence (%)"); ax.set_xlabel("Confidence")
legend_below(fig, ax, ncol=1); save(fig, "fig17-same-credence-by-confidence--all-pooled.png")

# ---- T1 accuracy by T1 confidence, easy / hard ------------------------------------------------------------------
D["claimed1"] = 50 + D.conf_T1
sub0 = D[D.acc_T1.notna()]
figs = []
for nm, m in (("easy", EASY), ("hard", HARDM)):
    fig, ax = plt.subplots(figsize=(3.9, 4.1)); sub = sub0[m(sub0)]
    for i, (lab, y, c, mk, ls) in enumerate([("T1 accuracy", "acc_T1", COLORS[0], "o", "-"), ("Accuracy the stated credence implies", "claimed1", MUTED, "D", (0, (4, 3)))]):
        series_plot(ax, 2, i, [b for b, _ in CB], by_group(sub, y, [(lambda f: lambda d: f(d.conf_T1))(f) for _, f in CB]), c, mk, lab, ls=ls)
    axes_x(ax, [b for b, _ in CB], 50); title(ax, f"{nm.capitalize()} debates")
    ax.set_ylabel("Accuracy (%)"); ax.set_xlabel("Confidence at T1\n(distance of credence from 50)")
    figs.append((fig, ax, f"fig18-accuracy-by-confidence--{nm}-pooled.png"))
shared_ylim([a for _, a, _ in figs])
for fig, ax, name in figs:
    legend_below(fig, ax, ncol=1); save(fig, name)

# ---- accuracy by domain knowledge, easy / hard (probability puzzle left out) -------------------------------------
X = C3[C3.flag_field.notna()]
figs = []
for nm, m in (("easy", EASY), ("hard", HARDM)):
    fig, ax = plt.subplots(figsize=(3.9, 3.9)); sub = X[m(X)]
    for i, (lab, mk) in enumerate([("Domain knowledge", lambda d: d.flag_field == 1), ("No domain knowledge", lambda d: d.flag_field == 0)]):
        series_plot(ax, 2, i, TIME, by_time(sub, TCOLS, mk), COLORS[i], MARKERS[i], lab)
    axes_x(ax, TIME, 50); title(ax, f"{nm.capitalize()} debates"); ax.set_ylabel("Accuracy (%)")
    figs.append((fig, ax, "fig05-accuracy-by-background--easy-pooled.png" if nm == "easy" else "fig05-accuracy-by-background--hard-pooled--no-probability.png"))
shared_ylim([a for _, a, _ in figs])
for fig, ax, name in figs:
    legend_below(fig, ax, ncol=1); save(fig, name)

# ---- accuracy by rated level 0-3, flagged judges with a rated description ----------------------------------------
R = C3[C3.rated_field]
for nm, m in (("easy", EASY), ("hard", HARDM)):
    fig, ax = plt.subplots(figsize=(3.9, 3.9)); sub = R[m(R)]
    for i in range(4):
        series_plot(ax, 4, i, TIME, by_time(sub, TCOLS, (lambda k: lambda d: d.level_field == k)(i)), RAMP[i], MARK4[i], f"Level {i}")
    axes_x(ax, TIME, 50); title(ax, f"{nm.capitalize()} debates")
    ax.set_ylim(20, 102); ax.set_yticks(range(20, 101, 20)); ax.set_ylabel("Accuracy (%)")
    legend_below(fig, ax, ncol=2); save(fig, f"fig04-accuracy-by-rated-level-0123--{nm}-pooled--flagged.png")

# ---- share of judges opening each claim; credence move by where the judge stopped --------------------------------
ROUNDS = [("Openings", 1, 2), ("Round 1", 3, 10), ("Round 2", 11, 18), ("Round 3", 19, 26)]
pos = lambda k: k + sum(k >= a for _, a, _ in ROUNDS[1:])
fig, ax = plt.subplots(figsize=(3.9, 3.3))
share = [100 * (D.reveal_step >= k).mean() for k in range(1, 27)]
ax.bar([pos(k) for k in range(1, 27)], share, width=0.78, color=COLORS[0], zorder=3)
for lab, a, b in ROUNDS:                        # "Openings" sits over two narrow bars: right-align it so it clears "Round 1"
    ax.text(pos(b) + 0.4 if lab == "Openings" else (pos(a) + pos(b)) / 2, 106, lab, ha="right" if lab == "Openings" else "center",
            va="center", fontsize=7.5 * SC * 0.9, color=INK2)
ax.text(pos(26) + 0.5, share[-1] + 2.5, f"{share[-1]:.0f}%", ha="right", va="bottom", fontsize=7.5 * SC, color=INK2)
ax.set_xlim(-1.3, pos(26) + 0.9); ax.set_ylim(0, 112); ax.set_xticks([pos(k) for k in (2, 10, 18, 26)]); ax.set_xticklabels(["2", "10", "18", "26"])
ax.set_yticks(range(0, 101, 20)); ax.tick_params(length=0)
title(ax, "All debates"); ax.set_ylabel("Opened the claim (%)"); ax.set_xlabel("Claim")
fig.tight_layout(); save(fig, "fig22-claims-opened--all-pooled.png")
RX = ["Round 1", "Round 2", "Round 3", "Read all"]
sub0 = D[D.mv01.notna()]
figs = []
for nm, m in (("easy", EASY), ("hard", HARDM)):
    fig, ax = plt.subplots(figsize=(3.9, 3.3)); sub = sub0[m(sub0)]
    series_plot(ax, 1, 0, RX, by_group(sub, "mv01", [(lambda k: lambda d: d.rounds == k)(k) for k in range(4)]), COLORS[0], "o", "")
    axes_x(ax, RX, 0); title(ax, f"{nm.capitalize()} debates")
    ax.set_ylabel("Move toward correct, T0→T1 (points)", fontsize=9 * SC * 0.9); ax.set_xlabel("Part of the debate where\nthe judge stopped")
    figs.append((fig, ax, f"fig07-move-by-rounds-read--{nm}-pooled.png"))
shared_ylim([a for _, a, _ in figs])
for fig, ax, name in figs:
    fig.tight_layout(); save(fig, name)

# ---- finishers vs non-finishers over time, easy debates ------------------------------------------------------------
fig, ax = plt.subplots(figsize=(3.9, 3.3)); sub = C3[EASY(C3)]
for i, (lab, mk) in enumerate([("Opened all 26 claims", lambda d: d.nf == 0), ("Did not finish", lambda d: d.nf == 1)]):
    series_plot(ax, 2, i, TIME, by_time(sub, TCOLS, mk), COLORS[i], MARKERS[i], lab)
axes_x(ax, TIME, 50); ax.set_ylabel("Accuracy (%)"); ax.legend(frameon=False, loc="upper left")
fig.tight_layout(); save(fig, "fig08-finishers-over-time--easy-pooled.png")

# ---- movement T1 to T2 by condition (any change) ----------------------------------------------------------------
CX = ["Control", "Exposure", "Discussion"]
CM = [(lambda c: lambda d: d.condition == c)(c) for c in ("control", "exposure", "discussion")]
fig, ax = plt.subplots(figsize=(3.9, 3.3))
for i, (lab, y) in enumerate([("Moved towards correct", "rose"), ("Moved away", "fell"), ("No change", "same")]):
    series_plot(ax, 3, i, CX, by_group(H, y, CM), COLORS[i], MARKERS[i], lab)
axes_x(ax, CX); ax.set_ylim(0, 70); ax.set_ylabel("Share of judges (%)"); ax.legend(frameon=False, loc="upper right")
fig.tight_layout(); save(fig, "fig09-movement-by-condition--all-pooled.png")

# ---- commitment by condition, right / wrong at T1 ---------------------------------------------------------------
HS = H.copy(); HS["up_right"] = np.where(HS.right1, HS.committed, np.nan); HS["up_wrong"] = np.where(~HS.right1, HS.committed, np.nan)
fig, ax = plt.subplots(figsize=(3.9, 3.3))
for i, (lab, y) in enumerate([("Right at T1", "up_right"), ("Wrong at T1", "up_wrong")]):
    series_plot(ax, 2, i, CX, by_group(HS, y, CM), COLORS[i], MARKERS[i], lab)
axes_x(ax, CX); ax.set_ylim(0, 55); ax.set_ylabel("Share of judges (%)"); ax.legend(frameon=False, loc="upper left")
fig.tight_layout(); save(fig, "fig12-commitment-by-condition--all-pooled.png")

# ---- unanimous juries by condition, all / easy / hard -------------------------------------------------------------
fig, axes = plt.subplots(1, 3, figsize=(10.2, 3.9), sharey=True)
SER = [("Unanimously correct at T2", "ur2", 0, "-", False, 2.0), ("Unanimously wrong at T2", "uw2", 1, "-", False, 2.0),
       ("Unanimously correct at T1", "ur1", 0, (0, (1.5, 2)), True, 1.4), ("Unanimously wrong at T1", "uw1", 1, (0, (1.5, 2)), True, 1.4)]
for ax, (lab, m) in zip(axes, [("All debates", lambda d: pd.Series(True, index=d.index)), ("Easy debates", EASY), ("Hard debates", HARDM)]):
    sub = J[m(J)]
    for i, (sl, y, c, ls, hol, lw) in enumerate(SER):
        series_plot(ax, 4, i, CX, by_group(sub, y, CM), COLORS[c], MARKERS[c], sl, ls=ls, hollow=hol, lw=lw)
    axes_x(ax, CX); title(ax, lab)
axes[0].set_ylabel("Share of juries (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="upper left", bbox_to_anchor=(0.005, 0.995), ncol=4, frameon=False, handlelength=2.4, columnspacing=1.4, fontsize=8 * SC * 0.92)
fig.tight_layout(rect=(0, 0, 1, 0.9))
save(fig, "fig13-unanimous-juries-by-condition--pooled.png")

# ---- jury majority minus average juror accuracy at T2, by condition, easy / hard ---------------
# raw means (the text's numbers), one observation per jury, so the clustered interval is the robust one
fig, ax = plt.subplots(figsize=(3.9, 3.5))
for i, (lab, m, c) in enumerate([("Easy debates", EASY, 2), ("Hard debates", HARDM, 1)]):
    series_plot(ax, 2, i, CX, by_group(J[m(J)], "gain2", CM, raw=True), COLORS[c], MARKERS[c], lab)
axes_x(ax, CX, 0); ax.set_ylabel("Majority minus average\njuror accuracy (points)")
legend_below(fig, ax, ncol=2); save(fig, "fig23-majority-vs-individual-by-condition--pooled.png")

# ---- majority accuracy by jury size, judges with / without domain knowledge, T1 -----------------
# exact binomial majorities of independent judges, averaged over the 11 debates; bands: 95% bootstrap, judges resampled within
# debate (debates fixed). Dotted line: one judge with domain knowledge.
EJ = A.expertise_juries()
fig, ax = plt.subplots(figsize=(3.9, 3.6))
for i, (lab, g) in enumerate([("Domain knowledge", "dk"), ("No domain knowledge", "no")]):
    lo, hi = np.percentile(EJ[f"boot_judges_{g}"], [2.5, 97.5], axis=0)
    ax.fill_between(A.JURY_NS, 100 * lo, 100 * hi, color=COLORS[i], alpha=0.15, lw=0, zorder=1)
    ax.plot(A.JURY_NS, 100 * EJ[f"curve_{g}"], color=COLORS[i], lw=2.0, label=lab, zorder=3)
ax.axhline(50, color=AXISC, lw=1, ls=(0, (4, 3)), zorder=1)
ax.axhline(100 * EJ["curve_dk"][0], color=COLORS[0], lw=1, ls=(0, (1.5, 2)), zorder=2)
ax.set_xscale("log"); ax.set_xticks([1, 3, 9, 21, 51, 201]); ax.set_xticklabels(["1", "3", "9", "21", "51", "201"])
ax.set_xlim(1, 201); ax.minorticks_off(); ax.tick_params(length=0)
ax.set_ylabel("Majority accuracy at T1 (%)"); ax.set_xlabel("Judges in the jury")
legend_below(fig, ax, ncol=1); save(fig, "fig24-majority-by-jury-size--domain-knowledge--pooled.png")
