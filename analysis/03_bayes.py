#!/usr/bin/env python3
"""The Bayesian analyses behind the paper's numbers, fitted to the public data.

Models, priors and sampler settings are those of the two preregistrations (Experiment 1: https://osf.io/43ema/,
Experiment 2: https://osf.io/mp958/):

  Experiment 1
    lin         H1-H3: jury mean log-odds at T2 ~ condition + centred T1 mean + transcript; contrasts N(0, 0.4)
    lin_sens    the same with contrast priors N(0, 0.2) and N(0, 0.8), and under four more seeds
    beta        sensitivity (b): Beta mixed model of individual T2 credences
    h4          jury majority correct at T2 (logistic); contrasts N(0, 1)
    h5          discordant juries, closed-form binomial Bayes factors
    h6          individual vote correct at T2 (mixed logistic, jury SD by condition)
    h6_seeds    the same under four more seeds (how far its estimates move from one MCMC run to another)
    difficulty  the H1-H3 model on easy and on hard transcripts separately
    shift1      the model later preregistered for Experiment 2, on Experiment 1's majority-shift scores:
                all juries, and juries whose T1 majority was wrong
  Experiment 2
    shift2      H1/H2 on the majority-shift score, contrast prior N(0, 0.2); priors N(0, 0.1) and N(0, 0.4);
                five seeds; one-sided permutation tests

Every fit also records the diagnostics the appendices quote (rank-normalised R-hat, bulk and tail ESS, divergences,
per-chain E-BFMI, at every step of the sampler ladder) and writes, for the accepted run, R-hat and ESS of every
parameter, an energy plot and rank plots of the contrasts to results/diagnostics/. The main fits also get their
posterior predictive checks (PPCs):
lin (SD of the T2 jury mean by condition), h4 (share of correct T2 majorities), h6 (share of unanimous juries) and
shift2 (SD of the majority-shift score and share of juries above 0). The further fits that only the appendices
report are in 08_bayes_appendix.py, which reuses this file's models.

Bayes factors are directional Savage-Dickey: BF+0 = [prior density at 0 / posterior density at 0] x
P(contrast > 0 | data) / (1/2), the prior density analytic and the posterior density from R's logspline (the
ArviZ KDE as a check), as preregistered.

    python 03_bayes.py [--only lin,h4,...] [--quick]      ->  results/bayes.json, results/diagnostics/
"""
import argparse
import itertools
import json
import re
import subprocess
import tempfile
import time
import warnings
from pathlib import Path

import numpy as np
from scipy import integrate, optimize, stats

import common as C

TR = "C(transcript, Sum)"
SEED1 = 20261027            # seed of the Experiment 1 analyses
SEED1_SHIFT = 20261104      # seed of the exploratory majority-shift fits on Experiment 1
SEED2 = 20261113            # seed of the Experiment 2 analyses
EXTRA_SEEDS = [1, 2, 3, 4]
SECTIONS = ["lin", "lin_sens", "beta", "h4", "h5", "h6", "h6_seeds", "difficulty", "shift1", "shift2"]
LADDER = [dict(tune=2000, target_accept=0.9),                    # preregistered default
          dict(tune=4000, target_accept=0.95),
          dict(tune=4000, target_accept=0.99),
          dict(tune=4000, target_accept=0.99, init="jitter+adapt_full", max_treedepth=12)]
QUICK = False

R_LOGSPLINE = """
args <- commandArgs(trailingOnly = TRUE)
suppressPackageStartupMessages(library(logspline))
x <- scan(args[1], what = double(), quiet = TRUE)
cat(sprintf('%.17g\\n', dlogspline(0, logspline(x))))
"""


def software():
    """Versions of the packages the fits depend on (saved with the results; the appendices name them)."""
    from importlib import metadata
    v = {p: metadata.version(p) for p in ("bambi", "pymc", "arviz")}
    r = subprocess.run(["Rscript", "-e", 'cat(as.character(packageVersion("logspline")))'], capture_output=True, text=True)
    return v | dict(logspline=r.stdout.strip())


def density_at_zero_logspline(x):
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "draws.txt"
        np.savetxt(f, x, fmt="%.17g")
        p = subprocess.run(["Rscript", "-e", R_LOGSPLINE, str(f)], capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr)
    return float(p.stdout.strip().splitlines()[-1])


def density_at_zero_kde(x):
    import arviz as az
    grid, pdf = az.kde(x)
    return float(np.interp(0.0, grid, pdf))


def summarise(x, prior_sd):
    """Posterior median, 95% HDI, P(>0) and the directional Savage-Dickey BF of a contrast with a N(0, prior_sd) prior."""
    import arviz as az
    x = np.asarray(x, float).ravel()
    lo, hi = az.hdi(x, hdi_prob=0.95)
    prior0 = stats.norm(0, prior_sd).pdf(0)
    p_pos = float((x > 0).mean())
    return dict(median=float(np.median(x)), hdi=[float(lo), float(hi)], p_pos=p_pos,
                bf=float(prior0 / density_at_zero_logspline(x) * p_pos / 0.5),
                bf_kde=float(prior0 / density_at_zero_kde(x) * p_pos / 0.5))


def write_diagnostics(idata, post, keep, contrasts, stem):
    """results/diagnostics/<stem>_parameters.csv (rank R-hat, bulk and tail ESS of every element of every parameter
    and contrast), <stem>_energy.png and <stem>_rank.png (rank plots of the contrasts)."""
    import arviz as az
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pandas as pd
    out = C.RESULTS / "diagnostics"
    out.mkdir(parents=True, exist_ok=True)
    st = dict(rhat=az.rhat(post[keep], method="rank"), ess_bulk=az.ess(post[keep], method="bulk"), ess_tail=az.ess(post[keep], method="tail"))
    rows = []
    for v in keep:
        da = st["rhat"][v]
        labels = [",".join(map(str, ix)) for ix in itertools.product(*(da[d].values for d in da.dims))] or [""]
        vals = {k: x[v].values.ravel() for k, x in st.items()}
        rows += [dict(parameter=v, element=lab, **{k: float(x[i]) for k, x in vals.items()}) for i, lab in enumerate(labels)]
    pd.DataFrame(rows).to_csv(out / f"{stem}_parameters.csv", index=False, encoding="utf-8")
    az.plot_energy(idata)
    plt.gcf().savefig(out / f"{stem}_energy.png", dpi=110)
    plt.close("all")
    idata.posterior = post                       # so that the contrasts can be plotted
    az.plot_rank(idata, var_names=list(contrasts))
    plt.gcf().savefig(out / f"{stem}_rank.png", dpi=110)
    plt.close("all")


def fit(build, contrasts, seed, prior_sd, label):
    """Fit with the preregistered ladder of sampler settings until the diagnostics pass (rank R-hat <= 1.01 for every
    parameter and contrast, no divergences, E-BFMI > 0.3 per chain). The preregistration's further remedies (changes
    to the model) are not implemented: if the four sampler steps all fail, the fit is reported as not accepted."""
    import arviz as az
    t0 = time.time()
    steps = []
    for i, st in enumerate(LADDER[:1] if QUICK else LADDER):
        model = build()
        idata = model.fit(draws=1000 if QUICK else 10_000, chains=4, cores=4, random_seed=seed, progressbar=False,
                          idata_kwargs={"log_likelihood": False}, **st)
        post = idata.posterior
        for name, (a, b) in contrasts.items():
            post[name] = post[a] - post[b]
        keep = [v for v in post.data_vars if v not in ("mu", "p")]
        rhat = az.rhat(post[keep], method="rank")
        rmax = max(float(np.nanmax(rhat[v].values)) for v in keep)
        div = int(idata.sample_stats["diverging"].values.sum())
        bfmi = [float(v) for v in az.bfmi(idata)]
        ok = rmax <= 1.01 and div == 0 and min(bfmi) > 0.3
        eb, et = az.ess(post[keep], method="bulk"), az.ess(post[keep], method="tail")
        steps.append(dict(step=i, rhat_max=rmax, divergences=div, ebfmi_min=min(bfmi), ebfmi=bfmi, ok=ok,
                          ess_bulk_min=min(float(np.nanmin(eb[v].values)) for v in keep),
                          ess_tail_min=min(float(np.nanmin(et[v].values)) for v in keep), **st))
        if ok:
            break
    stem = re.sub(r"[^a-z0-9.]+", "_", label.lower()).strip("_") + f"_seed{seed}"
    out = dict(accepted=ok, ladder=steps, seed=seed, diagnostics=stem,
               contrasts={name: summarise(post[name].values, prior_sd) for name in contrasts})
    if not QUICK:
        write_diagnostics(idata, post, keep, contrasts, stem)
    print(f"  [{label}] seed {seed}: accepted={ok} at ladder step {steps[-1]['step']} ({time.time() - t0:.0f} s)  " +
          "; ".join(f"{k} {v['median']:+.3f} [{v['hdi'][0]:+.3f}, {v['hdi'][1]:+.3f}] BF {v['bf']:.3g}"
                    for k, v in out["contrasts"].items()), flush=True)
    return out, idata, model


# ---------------------------------------------------------------- posterior predictive checks

PPC_SEEDS = [0, 1, 2, 3, 4]      # the first is the reported interval; the others show how far its bounds move


def ppc(model, idata, data, stats_by_name):
    """Observed value and 95% posterior-predictive interval of each statistic, by condition. stats_by_name:
    {name: f(y)} with y a (draws, observations) array in the row order of `data`, returning {condition: (draws,)}.
    The predictive draw is repeated under PPC_SEEDS; 'lo_range' / 'hi_range' give the spread of each bound."""
    resp = model.response_component.term.name
    obs_y = data[resp].to_numpy(float)[None, :]
    out = {name: {} for name in stats_by_name}
    sims = []
    for seed in PPC_SEEDS[:1] if QUICK else PPC_SEEDS:
        pp = model.predict(idata, kind="response", inplace=False, random_seed=seed)
        y = pp.posterior_predictive[resp].values
        sims.append(y.reshape(-1, y.shape[-1]))
    for name, stat in stats_by_name.items():
        obs = stat(obs_y)
        per = [stat(y) for y in sims]
        for a in obs:
            q = [(float(np.quantile(x[a], 0.025)), float(np.quantile(x[a], 0.975))) for x in per]
            o = float(obs[a][0])
            out[name][a] = dict(observed=o, lo=q[0][0], hi=q[0][1], inside=bool(q[0][0] <= o <= q[0][1]),
                                lo_range=[min(v[0] for v in q), max(v[0] for v in q)],
                                hi_range=[min(v[1] for v in q), max(v[1] for v in q)])
    return out


def by_condition(d, f):
    idx = {a: np.flatnonzero(d["condition"].to_numpy() == a) for a in C.CONDS}
    return lambda y: {a: f(y[:, i]) for a, i in idx.items()}


def unanimous_by_condition(P):
    """Share of juries whose three T2 votes agree, among juries with three jurors in the fitted sample."""
    pos = {j: i for j, i in P.reset_index(drop=True).groupby("jury").indices.items() if len(i) == 3}
    cond = P.groupby("jury")["condition"].first()

    def stat(y):
        out = {}
        for a in C.CONDS:
            s = np.stack([y[:, pos[j]] for j in pos if cond[j] == a], axis=1).sum(axis=2)
            out[a] = ((s == 0) | (s == 3)).mean(axis=1)
        return out
    return stat


# ---------------------------------------------------------------- model builders (priors as preregistered)

E1 = {"H1": ("discussion", "control"), "H2": ("discussion", "exposure"), "H3": ("exposure", "control")}
E2 = {"H1": ("discussion", "control"), "H2": ("exposure", "control"), "disc-exp": ("discussion", "exposure")}


def cond_priors(contrast_sd):
    import bambi as bmb
    # three independent N(0, s/sqrt(2)) condition effects, so every pairwise contrast is N(0, s)
    return {a: bmb.Prior("Normal", mu=0, sigma=contrast_sd / np.sqrt(2)) for a in C.CONDS}


def lin_model(J, contrast_sd):
    import bambi as bmb
    d = J.assign(t2=J["mean_L2"], t1c=J["mean_L1"] - J["mean_L1"].mean())

    def build():
        pri = {"Intercept": bmb.Prior("Normal", mu=0, sigma=0.75), "t1c": bmb.Prior("Normal", mu=0.5, sigma=0.5),
               "sigma": bmb.Prior("HalfNormal", sigma=1.5), TR: bmb.Prior("Normal", mu=0, sigma=1.0), **cond_priors(contrast_sd)}
        return bmb.Model(f"t2 ~ 1 + control + exposure + discussion + t1c + {TR}", d, priors=pri)
    return build


def h4_model(J):
    import bambi as bmb
    d = J.assign(c1=J["maj1"].astype(float), c2=J["maj2"].astype(int))

    def build():
        pri = {"Intercept": bmb.Prior("Normal", mu=0, sigma=1.5), "c1": bmb.Prior("Normal", mu=1, sigma=1.5),
               TR: bmb.Prior("Normal", mu=0, sigma=1.5), **cond_priors(1.0)}
        return bmb.Model(f"c2 ~ 1 + control + exposure + discussion + c1 + {TR}", d, family="bernoulli", priors=pri)
    return build


def h6_model(P):
    import bambi as bmb
    d = P.copy()

    def build():
        sd = bmb.Prior("HalfNormal", sigma=3)
        pri = {"Intercept": bmb.Prior("Normal", mu=0, sigma=1.5), "v1": bmb.Prior("Normal", mu=1, sigma=1.5),
               TR: bmb.Prior("Normal", mu=0, sigma=1.5), **cond_priors(1.0),
               **{f"{a}|jury": bmb.Prior("Normal", mu=0, sigma=sd) for a in C.CONDS}}
        f = (f"v2 ~ 1 + control + exposure + discussion + v1 + {TR}"
             " + (0 + control|jury) + (0 + exposure|jury) + (0 + discussion|jury)")
        return bmb.Model(f, d, family="bernoulli", priors=pri, noncentered=True)
    return build


def beta_model(P):
    import bambi as bmb
    d = P.assign(cred2=P["c2"] / 100, t1c=P["L1"] - P["L1"].mean())

    def build():
        pri = {"Intercept": bmb.Prior("Normal", mu=0, sigma=0.75), "t1c": bmb.Prior("Normal", mu=0.5, sigma=0.5),
               TR: bmb.Prior("Normal", mu=0, sigma=1.0), **cond_priors(0.4),
               "1|jury": bmb.Prior("Normal", mu=0, sigma=bmb.Prior("HalfNormal", sigma=2)),
               "kappa": bmb.Prior("Gamma", alpha=0.01, beta=0.01)}
        return bmb.Model(f"cred2 ~ 1 + control + exposure + discussion + t1c + {TR} + (1|jury)", d, family="beta", priors=pri)
    return build


def shift_model(J, contrast_sd, y="shift"):
    """Experiment 2's preregistered model: majority-shift score ~ condition + transcript. y="dlog": the same model on the mean
    signed change in log-odds toward the initial majority favourite (its sensitivity analysis)."""
    import bambi as bmb
    d = J[[y, "transcript"] + C.CONDS].rename(columns={y: "shift"}).copy()

    def build():
        pri = {"Intercept": bmb.Prior("Normal", mu=0, sigma=0.5), "sigma": bmb.Prior("HalfNormal", sigma=1),
               TR: bmb.Prior("Normal", mu=0, sigma=0.5), **cond_priors(contrast_sd)}
        return bmb.Model(f"shift ~ 1 + control + exposure + discussion + {TR}", d, priors=pri)
    return build


# ---------------------------------------------------------------- H5 and the permutation test

def h5(J):
    """Discordant juries (majority verdict differs between T1 and T2): x improving out of k ~ Binomial(k, theta).
    BF+0: theta ~ U(.5, 1) vs theta = .5; BF-0: U(0, .5); BF01: theta = .5 vs U(0, 1). By numerical integration."""
    out = {}
    for a in C.CONDS:
        d = J[J["condition"] == a]
        k = int((d["maj1"] != d["maj2"]).sum())
        x = int(((d["maj1"] == 0) & (d["maj2"] == 1)).sum())
        lik = lambda th: stats.binom.pmf(x, k, th)
        m0 = lik(0.5)
        m_plus = integrate.quad(lik, 0.5, 1)[0] / 0.5
        m_minus = integrate.quad(lik, 0, 0.5)[0] / 0.5
        m1 = integrate.quad(lik, 0, 1)[0]
        post = stats.beta(x + 1, k - x + 1)                 # posterior of theta under a uniform(0, 1) prior
        w = optimize.minimize_scalar(lambda p: post.ppf(p + 0.95) - post.ppf(p), bounds=(0, 0.05), method="bounded",
                                     options=dict(xatol=1e-12)).x
        # the same under the confirmatory prior U(.5, 1): Beta(x+1, k-x+1) truncated to (.5, 1)
        lo_mass = post.cdf(0.5)
        trunc_median = float(post.ppf(lo_mass + 0.5 * (1 - lo_mass)))
        out[a] = dict(juries=len(d), discordant=k, improving=x, bf_plus=float(m_plus / m0), bf_minus=float(m_minus / m0),
                      bf01=float(m0 / m1), theta_median=float(post.median()),
                      theta_hdi=[float(post.ppf(w)), float(post.ppf(w + 0.95))],
                      theta_median_under_U_half_1=trunc_median, p_theta_gt_half=float(post.sf(0.5)))
    return out


def perm_test(J, a, b, n, seed):
    """One-sided permutation p for mean score(a) - mean score(b): condition labels of the two conditions' juries
    shuffled within transcript; p = (hits + 1) / (n + 1)."""
    rng = np.random.default_rng(seed)
    d = J[J["condition"].isin([a, b])]
    obs = d.loc[d["condition"] == a, "shift"].mean() - d.loc[d["condition"] == b, "shift"].mean()
    n_a = int((d["condition"] == a).sum())
    sums = np.zeros(n)
    for _, g in d.groupby("transcript"):
        v = g["shift"].to_numpy(float)
        ka = int((g["condition"] == a).sum())
        for start in range(0, n, 100_000):                               # in chunks, to bound memory
            m = min(100_000, n - start)
            order = np.argsort(rng.random((m, len(v))), axis=1)          # a random permutation per row
            sums[start:start + m] += v[order][:, :ka].sum(1)             # the first ka shuffled juries play condition a
    total = d["shift"].sum()
    diff = sums / n_a - (total - sums) / (len(d) - n_a)
    hits = int((diff >= obs - 1e-12).sum())
    return dict(diff=float(obs), p=(hits + 1) / (n + 1), n=n)


# ---------------------------------------------------------------- main

def main():
    global QUICK
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", default=",".join(SECTIONS))
    ap.add_argument("--quick", action="store_true", help="smoke test: 1,000 draws, no ladder (results not saved)")
    a = ap.parse_args()
    QUICK = a.quick
    only = a.only.split(",")
    warnings.filterwarnings("ignore", category=FutureWarning)
    import logging
    logging.getLogger("pymc").setLevel(logging.ERROR)
    path = C.RESULTS / "bayes.json"
    R = json.loads(path.read_text(encoding="utf-8")) if path.exists() and not QUICK else {}

    P1, J1 = C.analysed("exp1")
    P2, J2 = C.analysed("exp2")

    def done(name, value):
        R[name] = value
        R["software"] = software()
        if not QUICK:
            C.save("bayes", R)

    if "lin" in only:
        print("lin (H1-H3)", flush=True)
        r, idata, model = fit(lin_model(J1, 0.4), E1, SEED1, 0.4, "lin")
        d = J1.assign(t2=J1["mean_L2"])
        r["ppc"] = ppc(model, idata, d, dict(sd=by_condition(d, lambda y: y.std(axis=1, ddof=1))))
        done("lin", r)
    if "lin_sens" in only:
        print("lin sensitivity: priors and seeds", flush=True)
        out = {f"prior_{s}": fit(lin_model(J1, s), E1, SEED1, s, f"lin prior {s}")[0] for s in (0.2, 0.8)}
        d = J1.assign(t2=J1["mean_L2"])
        for s in EXTRA_SEEDS:
            r, idata, model = fit(lin_model(J1, 0.4), E1, s, 0.4, "lin")
            # the PPC again under this seed: shows how far an interval bound moves from one MCMC run to another
            r["ppc"] = ppc(model, idata, d, dict(sd=by_condition(d, lambda y: y.std(axis=1, ddof=1))))
            out[f"seed_{s}"] = r
        done("lin_sens", out)
    if "beta" in only:
        print("beta mixed model (sensitivity b)", flush=True)
        done("beta", fit(beta_model(P1), E1, SEED1, 0.4, "beta")[0])
    if "h4" in only:
        print("h4", flush=True)
        r, idata, model = fit(h4_model(J1), E1, SEED1, 1.0, "h4")
        d = J1.assign(c2=J1["maj2"].astype(int))
        r["ppc"] = ppc(model, idata, d, dict(share_correct=by_condition(d, lambda y: y.mean(axis=1))))
        done("h4", r)
    if "h5" in only:
        r = h5(J1)
        print("h5", r["discussion"], flush=True)
        done("h5", r)
    if "h6" in only or "h6_seeds" in only:
        M, _ = C.tables("exp1")
        H = M[~M["solo"] & ~M["ai_use"] & ~M["lost_member"] & M["c1"].notna() & M["c2"].notna()].copy()
        H["v2"] = H["v2"].astype(int)
        for c in C.CONDS:
            H[c] = (H["condition"] == c).astype(float)
        H = H.reset_index(drop=True)
    if "h6" in only:
        print("h6", flush=True)
        r, idata, model = fit(h6_model(H), E1, SEED1, 1.0, "h6")
        r["jurors"] = len(H)
        r["ppc"] = ppc(model, idata, H, dict(unanimous=unanimous_by_condition(H)))
        done("h6", r)
    if "h6_seeds" in only:
        print("h6 under four more seeds", flush=True)
        out = {}
        for s in EXTRA_SEEDS:
            f = fit(h6_model(H), E1, s, 1.0, "h6")[0]
            out[str(s)] = dict(contrasts=f["contrasts"], ladder=f["ladder"], accepted=f["accepted"])
            done("h6_seeds", out)
    if "difficulty" in only:
        print("difficulty split of the H1-H3 model", flush=True)
        import arviz as az
        out, draws = {}, {}
        for d in ("easy", "hard"):
            r, idata, _ = fit(lin_model(J1[J1["difficulty"] == d], 0.4), E1, SEED1, 0.4, f"lin {d}")
            out[d] = r | dict(juries=int((J1["difficulty"] == d).sum()))
            draws[d] = {h: idata.posterior[h].values.ravel() for h in E1}
        # hard minus easy, from the two independent posteriors (draws paired in order)
        out["hard_minus_easy"] = {}
        for h in E1:
            x = draws["hard"][h] - draws["easy"][h]
            lo, hi = az.hdi(x, hdi_prob=0.95)
            out["hard_minus_easy"][h] = dict(median=float(np.median(x)), hdi=[float(lo), float(hi)], p_pos=float((x > 0).mean()))
        done("difficulty", out)
    if "shift1" in only:
        print("majority-shift model on experiment 1", flush=True)
        W = J1[J1["maj1"] == 0]
        out = dict(all=fit(shift_model(J1, 0.2), E2, SEED1_SHIFT, 0.2, "shift exp1 all")[0],
                   wrong=fit(shift_model(W, 0.2), E2, SEED1_SHIFT, 0.2, "shift exp1 wrong-at-T1")[0])
        out["wrong"]["juries"] = len(W)
        # how much these Bayes factors move with the sampler seed
        out["wrong_seeds"] = {str(s): fit(shift_model(W, 0.2), E2, s, 0.2, "shift exp1 wrong-at-T1")[0]["contrasts"]
                              for s in EXTRA_SEEDS}
        out["all_seeds"] = {str(s): fit(shift_model(J1, 0.2), E2, s, 0.2, "shift exp1 all")[0]["contrasts"]
                            for s in EXTRA_SEEDS}
        done("shift1", out)
    if "shift2" in only:
        print("majority-shift model on experiment 2 (preregistered)", flush=True)
        r, idata, model = fit(shift_model(J2, 0.2), E2, SEED2, 0.2, "shift exp2")
        r["ppc"] = ppc(model, idata, J2, dict(sd=by_condition(J2, lambda y: y.std(axis=1, ddof=1)),
                                              share_positive=by_condition(J2, lambda y: (y > 0).mean(axis=1))))
        out = dict(main=r)
        out["prior_0.1"] = fit(shift_model(J2, 0.1), E2, SEED2, 0.1, "shift exp2 prior 0.1")[0]
        out["prior_0.4"] = fit(shift_model(J2, 0.4), E2, SEED2, 0.4, "shift exp2 prior 0.4")[0]
        seed_fits = {}
        for s in EXTRA_SEEDS:
            f, idata, model = fit(shift_model(J2, 0.2), E2, s, 0.2, "shift exp2")
            f["ppc"] = ppc(model, idata, J2, dict(sd=by_condition(J2, lambda y: y.std(axis=1, ddof=1)),
                                                  share_positive=by_condition(J2, lambda y: (y > 0).mean(axis=1))))
            seed_fits[str(s)] = f
        out["seeds"] = {s: f["contrasts"] for s, f in seed_fits.items()}
        out["seeds_ladder"] = {s: f["ladder"] for s, f in seed_fits.items()}
        out["seeds_ppc"] = {s: f["ppc"] for s, f in seed_fits.items()}
        n = 1000 if QUICK else 10_000
        out["perm"] = {h: perm_test(J2, x, y, n, SEED2) for h, (x, y) in (("H1", ("discussion", "control")),
                                                                         ("H2", ("exposure", "control")))}
        # the same test with many more shuffles, to show where the 10,000-shuffle p-value sits
        out["perm_1e6"] = {h: perm_test(J2, x, y, 1_000_000 if not QUICK else 1000, SEED2 + 1)
                           for h, (x, y) in (("H1", ("discussion", "control")), ("H2", ("exposure", "control")))}
        print("  permutation:", out["perm"], out["perm_1e6"], flush=True)
        done("shift2", out)


if __name__ == "__main__":
    main()
