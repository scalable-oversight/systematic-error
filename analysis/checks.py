#!/usr/bin/env python3
"""Shared by the check scripts (05, 10): comparing a computed value with the number printed in the paper.

Each check appends one row: where it is in the paper, the claim, the paper's value, the computed value, a verdict
and a comment. A row can carry `tex`: the piece(s) of the paper's LaTeX source that hold the number(s) it checks.
It is kept in results/*_rows.json as a pointer to the place in the paper and plays no part in the comparison.

Verdicts
  OK        the computed value rounds to the paper's number
  OK~       a simulation-based number (MCMC, bootstrap, permutation) that differs from the paper's only within
            the run-to-run noise of that simulation (the range over repeated runs is shown)
  DIFFERS   the computed value does not round to the paper's number, or the statement does not hold as written
  NOTE      nothing to compare numerically; see the comment
"""
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ROWS = []


def load(name):
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def rnd(x, nd):
    return float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def decimals(paper):
    s = str(paper).lstrip("+-").replace(",", "")
    return len(s.split(".")[1]) if "." in s else 0


def num(paper):
    return float(str(paper).replace(",", "").replace("+", ""))


def _add(section, claim, paper, shown, verdict, comment, tex):
    tex = [] if tex is None else [tex] if isinstance(tex, str) else list(tex)
    ROWS.append(dict(section=section, claim=claim, paper=str(paper), recomputed=shown, verdict=verdict, comment=comment, tex=tex))


def check(section, claim, paper, value, comment="", tex=None):
    """A deterministic number: OK if the recomputed value rounds to the printed one."""
    nd = decimals(paper)
    # a value that sits exactly on a rounding boundary (1/40 = 0.025) may be stored a hair above or below it
    ok = any(abs(rnd(v, nd) - num(paper)) < 1e-9 for v in (value, value + 1e-9, value - 1e-9))
    shown = f"{value:,.0f}" if float(value).is_integer() and nd == 0 else f"{value:.{nd + 2}f}"
    _add(section, claim, paper, shown, "OK" if ok else "DIFFERS", comment, tex)


def check_mc(section, claim, paper, value, lo=None, hi=None, comment="", tex=None):
    """A simulation-based number (MCMC, bootstrap, permutation). OK if the computed value rounds to the paper's number.
    OK~ if, once rounded, it is within one unit of the paper's last printed digit, or if the paper's number lies in
    the range of the same quantity over repeated runs (lo/hi: other seeds), where there is one. DIFFERS otherwise."""
    nd = decimals(paper)
    p = num(paper)
    unit = 10.0 ** -nd
    shown = f"{value:.{nd + 1}f}"
    if abs(rnd(value, nd) - p) < 1e-9:
        verdict = "OK"
    else:
        inside = abs(rnd(value, nd) - p) <= unit + 1e-9
        if lo is not None:
            inside = inside or rnd(min(lo, value), nd) - 1e-9 <= p <= rnd(max(hi, value), nd) + 1e-9
            shown += f" (range over runs {min(lo, value):.{nd + 1}f} to {max(hi, value):.{nd + 1}f})"
        verdict = "OK~" if inside else "DIFFERS"
    _add(section, claim, paper, shown, verdict, comment, tex)


def check_run(section, claim, paper, rerun, original, criterion_ok=True, comment="", tex=None, fmt=None):
    """A value that belongs to one particular MCMC run (R-hat, effective sample size, E-BFMI, a count of divergent
    transitions). It cannot be reproduced digit for digit: a refit's chains differ from the original run's even with
    the same seed (they depend on the order of the rows and on the machine). OK if this run rounds to the paper's
    number; OK~ if the paper's number is the one the original run recorded (supplementaries/original_runs.json) and
    this run leads to the same conclusion (criterion_ok); DIFFERS otherwise."""
    nd = decimals(paper)
    f = fmt or (lambda v: f"{v:,.0f}" if nd == 0 else f"{v:.{nd}f}")
    shown = f"{f(rerun)} in this run; {f(original)} in the original run"
    if abs(rnd(rerun, nd) - num(paper)) < 1e-9:
        verdict = "OK"
    elif abs(rnd(original, nd) - num(paper)) < 1e-9 and criterion_ok:
        verdict = "OK~"
    else:
        verdict = "DIFFERS"
    _add(section, claim, paper, shown, verdict, comment or "Run-specific: the paper quotes the original run.", tex)


def check_true(section, claim, paper, ok, shown, comment="", tex=None):
    _add(section, claim, paper, shown, "OK" if ok else "DIFFERS", comment, tex)


def note(section, claim, paper, shown, comment, tex=None):
    _add(section, claim, paper, shown, "NOTE", comment, tex)


def counts():
    return {v: sum(1 for r in ROWS if r["verdict"] == v) for v in ("OK", "OK~", "DIFFERS", "NOTE")}


def write_report(path, title, intro, rows_name):
    """results/<path>: the rows that are not a plain OK first, then every check by section. Also saves the rows as
    results/<rows_name>.json."""
    c = counts()
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    L = [f"# {title}", "", intro, "",
         f"**{len(ROWS)} checks: {c['OK']} OK, {c['OK~']} OK within simulation noise, {c['DIFFERS']} differ, {c['NOTE']} notes.**", "",
         "- **OK**: the computed value rounds to the number in the paper.",
         "- **OK~**: a simulation-based or run-specific number that differs from the paper's only by run-to-run noise.",
         "- **DIFFERS**: the computed value does not round to the number in the paper, or the statement does not hold as written.",
         "- **NOTE**: nothing to compare numerically; read the comment.", ""]
    flagged = [r for r in ROWS if r["verdict"] in ("DIFFERS", "NOTE", "OK~") or r["comment"].startswith("ORDER")]
    L += ["## Rows that are not a plain OK", "", "| where | claim | paper | computed | verdict | comment |", "|---|---|---|---|---|---|"]
    L += [f"| {esc(r['section'])} | {esc(r['claim'])} | {esc(r['paper'])} | {esc(r['recomputed'])} | {r['verdict']} | {esc(r['comment'])} |"
          for r in sorted(flagged, key=lambda r: {"DIFFERS": 0, "NOTE": 1, "OK~": 2}.get(r["verdict"], 3))]
    L += ["", "## All checks", ""]
    last = None
    for r in ROWS:
        if r["section"] != last:
            L += ["", f"### {r['section']}", "", "| claim | paper | computed | verdict | comment |", "|---|---|---|---|---|"]
            last = r["section"]
        L.append(f"| {esc(r['claim'])} | {esc(r['paper'])} | {esc(r['recomputed'])} | {r['verdict']} | {esc(r['comment'])} |")
    (RESULTS / path).write_text("\n".join(L) + "\n", encoding="utf-8")
    (RESULTS / f"{rows_name}.json").write_text(json.dumps(ROWS, indent=1), encoding="utf-8")
    print(f"{len(ROWS)} checks: {c}")
    for r in ROWS:
        if r["verdict"] not in ("OK", "NOTE"):
            print(f"  {r['verdict']:8} [{r['section']}] {r['claim']}: paper {r['paper']} | recomputed {r['recomputed']}")
