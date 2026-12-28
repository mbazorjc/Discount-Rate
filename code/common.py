"""Paths, study lists and the tables that several scripts share."""

from pathlib import Path

import pandas as pd

import model as M
from inputs import STUDIES

HERE = Path(__file__).resolve().parent
FLAT = not (HERE.parent / "data").is_dir()  # all files in one folder, or the code/ data/ results/ layout
ROOT = HERE if FLAT else HERE.parent
RESULTS = HERE if FLAT else ROOT / "results"
DATA = HERE if FLAT else ROOT / "data"
RESULTS.mkdir(exist_ok=True)

_sample = pd.read_csv(DATA / "studies.csv", encoding="utf-8-sig")
_reviewed = _sample.type.astype(str).str.lower().str.contains("journal|conference|proceeding|article")
REVIEWED = set(_sample[_reviewed].key)

MAIN = [k for k in STUDIES if k in REVIEWED]  # main sample: journal and conference papers
PLAIN_ALL = [k for k, s in STUDIES.items() if s["cls"] == "plain"]
PLAIN = [k for k in MAIN if STUDIES[k]["cls"] == "plain"]
FINANCE = [k for k in MAIN if STUDIES[k]["cls"] == "finance"]


def save(table, name):
    table.round(4).to_csv(RESULTS / name, index=False, encoding="utf-8-sig")


def rebuild(studies, **changes):
    """Rebuild every published cost. A change may be a value or a function of the parameter set."""
    rows = []
    for key, s in studies.items():
        for p in M.cases(s):
            c = {a: (b(p) if callable(b) else b) for a, b in changes.items()}
            p = {**p, **{a: b for a, b in c.items() if b is not None}}
            target, cost, rate, q = p["target"], M.lcoe(p), M.implied_rate(p, p["target"]), M.parts(p)
            rows.append(
                dict(
                    key=key,
                    country=s["country"],
                    cls=s["cls"],
                    basis=s["basis"],
                    case=p["case"],
                    corner=p["corner"],
                    stated_pct=100 * p["r"],
                    target=target,
                    rebuilt=cost,
                    gap_pct=100 * (cost / target - 1),
                    implied_pct=None if rate is None else 100 * rate,
                    rate_gap=None if rate is None else 100 * (rate - p["r"]),
                    occ=p["occ"],
                    implied_occ=M.tie_capital(p, target),
                    occ_multiple=M.tie_capital(p, target) / p["occ"],
                    capital_share_pct=100 * q["capital"] / cost,
                    cost_at_zero_rate=M.lcoe(p, 0),
                    one_point_pct=100 * (M.lcoe(p, p["r"] + 0.01) / cost - 1),
                )
            )
    return pd.DataFrame(rows)


def status(g, line=1.0):
    """Is the implied rate more than `line` points from the printed one?

    Where an input is a range, a study is outside only if the whole range is, and inside only if the whole range is.
    A rate that the study calls nominal, with no inflation given, cannot be compared.
    """
    if "nominal" in g.basis.iloc[0]:
        return "not comparable"
    if g.corner.nunique() > 1:
        lo, hi = g.rate_gap.min(), g.rate_gap.max()
        if lo > line or hi < -line:
            return "outside"
        return "inside" if max(abs(lo), abs(hi)) <= line else "undecided"
    return "outside" if g.rate_gap.abs().median() > line else "inside"


def summarize(table, line=1.0):
    return pd.DataFrame(
        [
            dict(
                key=k,
                cls=g.cls.iloc[0],
                country=g.country.iloc[0],
                stated=", ".join(dict.fromkeys(f"{x:g}" for x in g.stated_pct)),
                implied_low=g.implied_pct.min(),
                implied_high=g.implied_pct.max(),
                median_abs_rate_gap=g.rate_gap.abs().median(),
                median_abs_cost_gap_pct=g.gap_pct.abs().median(),
                implied_capital_multiple=g.occ_multiple.median(),
                status=status(g, line),
            )
            for k, g in table.groupby("key", sort=False)
        ]
    )


def expectation(summary):
    """The expectation set in advance: fewer than a third of plain studies outside, more than half of finance models."""

    def count(cls):
        u = summary[(summary.cls == cls) & summary.status.isin(["inside", "outside"])]
        return int((u.status == "outside").sum()), len(u)

    a, b = count("plain")
    c, d = count("finance")
    return dict(
        plain_outside=a,
        plain_comparable=b,
        finance_outside=c,
        finance_comparable=d,
        plain_half_holds=a / b < 1 / 3 if b else None,
        finance_half_holds=c / d > 1 / 2 if d else None,
    )


def cost_gap(key, **changes):
    """Gap between rebuilt and published cost, %: the median over cases, or the worst end of an open range.

    summarize() reports the median over both ends instead, so Colombia 2025 is 83.1 here and 81.9 there."""
    d = rebuild({key: STUDIES[key]}, **changes)
    return d.gap_pct.abs().max() if d.corner.nunique() > 1 else d.gap_pct.abs().median()
