"""Levelized-cost model: one plain formula for every study, or the study's own method where its paper shows one.

Units: costs per MWh; occ and decom in currency per kW; fom per kW-year; om, fuel, other per MWh;
r (discount rate) and cf (capacity factor) as fractions; build and life in years.
"""

import math

HOURS = 8.76  # thousand hours in a year: (per kW-year) / (HOURS * cf) is per MWh


def crf(r, n):
    """Capital recovery factor: the yearly payment that repays 1 over n years at rate r."""
    return 1 / n if abs(r) < 1e-12 else r / (1 - (1 + r) ** -n)


def idc(r, mode, build=None, profile=None):
    """Value at start-up of one unit of overnight cost."""
    if mode == "none" or abs(r) < 1e-12:
        return 1.0
    if mode == "even":  # even, continuous spending
        return ((1 + r) ** build - 1) / (build * math.log(1 + r))
    if mode == "yearend":  # equal payments at the end of each year
        return ((1 + r) ** build - 1) / (build * r)
    if mode == "uniform_midyear":  # Vietnam 2026, alternative
        return (1 + r) ** 0.5 * ((1 + r) ** build - 1) / (r * build)
    if mode == "prepaid":  # Vietnam 2026, alternative: all spent when construction starts
        return (1 + r) ** build
    if mode == "scurve":  # Vietnam 2026
        x = math.log(1 + r) * build
        return 0.5 * (1 + math.exp(x)) / (1 + (x / math.pi) ** 2)
    n = len(profile) if profile else 0
    if mode == "profile_applied":  # Mexico 2004, as its printed cost components follow
        return sum(w * (1 + r) ** (n - k) for k, w in enumerate(profile))
    if mode == "profile":  # Mexico 2004, as its formula is printed: divided by (1 + r)
        return sum(w * (1 + r) ** (n - k) for k, w in enumerate(profile)) / (1 + r)
    raise ValueError(mode)


def parts(p, r=None, **changes):
    """Capital, decommissioning, fixed and running cost per MWh."""
    q = {**p, **changes}
    r = q["r"] if r is None else r
    energy = HOURS * q["cf"] * q.get("net", 1.0)
    annuity = crf(r, q["life"])
    return dict(
        capital=q["occ"] * idc(r, q["idc"], q.get("build"), q.get("profile")) * annuity / energy,
        decom=q.get("decom", 0) * (1 + r) ** -q["life"] * annuity / energy,
        fixed=q["fom"] / energy,
        running=q["om"] + q["fuel"] + q.get("other", 0),
    )


def lcoe(p, r=None, **changes):
    """Levelized cost per MWh."""
    return sum(parts(p, r, **changes).values())


def solve(f, lo, hi, tol=1e-12):
    """Root of f between lo and hi by bisection; None if f does not change sign."""
    a, b = f(lo), f(hi)
    if a * b > 0:
        return None
    for _ in range(200):
        m = (lo + hi) / 2
        v = f(m)
        if a * v <= 0:
            hi = m
        else:
            lo, a = m, v
        if hi - lo < tol:
            break
    return (lo + hi) / 2


def implied_rate(p, target, **changes):
    """The rate at which the study's own inputs give its published cost."""
    return solve(lambda r: lcoe(p, r, **changes) - target, 0.0, 1.0)


def tie_capital(p, target, r=None, **changes):
    """Overnight cost per kW at which the plant costs `target` per MWh."""
    q = parts(p, r, **changes)
    return p["occ"] * (target - (sum(q.values()) - q["capital"])) / q["capital"]


def cases(study):
    """One parameter set for each published cost and each end of a range that the study leaves open."""
    out = []
    for c in study["cases"]:
        p = {k: v for k, v in study.items() if k not in ("cases", "why")}
        p.update(c)
        open_range = [k for k in ("build", "life") if isinstance(p.get(k), tuple)]
        for v in p[open_range[0]] if open_range else [None]:
            q = dict(p)
            if open_range:
                q[open_range[0]] = v
            q["corner"] = f"{open_range[0]} {v}" if open_range else ""
            out.append(q)
    return out
