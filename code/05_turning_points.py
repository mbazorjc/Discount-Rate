"""Where nuclear ties with the main rival, on each study's own inputs.

Writes turning_points.csv (tie rate, reactor price, gas price), turning_points_spread.csv (inputs varied) and rival_distance.csv.
"""

import numpy as np
import pandas as pd

import model as M
from common import MAIN, PLAIN, PLAIN_ALL, STUDIES, cost_gap, save
from rivals import ASSUMED, GAS_EFFICIENCY, GAS_PRICE, GJ_PER_MWH, PRICE_YEAR, RIVAL_COST, RIVAL_INPUTS, UGANDA_HYDRO, usd2024

gap = {k: cost_gap(k) for k in PLAIN_ALL}
nuclear = {k: M.cases(STUDIES[k])[0] for k in ("mexico2004", "uganda2022", "uzbekistan2026")}
cost_at = lambda plant, r, **c: M.lcoe({**plant, "r": r, "other": 0}, **c)


def tie_rate(p, q, lo=0.0, hi=0.6):
    """One rate for both plants at which they cost the same; -1 if nuclear is dearer even at zero; inf if cheaper up to 60%."""
    f = lambda r: M.lcoe(p, r) - M.lcoe(q, r)
    if f(lo) > 0:
        return -1.0
    if f(hi) < 0:
        return float("inf")
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (lo, m) if f(m) > 0 else (m, hi)
    return (lo + hi) / 2


# ---- the table behind the note
rows = []


def add(key, question, r, value, own):
    multiple = None if own is None or value is None else value / own
    rows.append(
        dict(
            key=key,
            question=question,
            rate_pct=None if r is None else 100 * r,
            value=value,
            own_value=own,
            multiple_of_own=multiple,
        )
    )


for key, p in nuclear.items():
    q = RIVAL_INPUTS[key]
    t = tie_rate(p, {**q, "r": p["r"], "other": 0})
    add(
        key,
        f"rate at which it ties with {RIVAL_COST[key][0]}, % (empty: none, nuclear dearer even at zero)",
        None,
        None if t < 0 else 100 * t,
        None,
    )
    add(key, "running cost of the reactor, US$ per MWh", 0.0, M.lcoe({**p, "occ": 0}), None)
    add(key, "whole cost of the main rival, US$ per MWh", 0.0, cost_at(q, 0.0), None)
add("uganda2022", "whole cost of hydropower, US$ per MWh", 0.0, cost_at(UGANDA_HYDRO, 0.0), None)
t = tie_rate({**UGANDA_HYDRO, "r": 0.05, "other": 0}, {**RIVAL_INPUTS["uganda2022"], "r": 0.05, "other": 0})
add("uganda2022", "rate up to which hydropower is cheaper than geothermal, %", None, 100 * t, None)
u, g = nuclear["uzbekistan2026"], RIVAL_INPUTS["uzbekistan2026"]
for r in (0, 0.03, 0.05, 0.07, 0.10):
    add(
        "uzbekistan2026",
        "gas price at which costs tie, US$ per GJ",
        r,
        (M.lcoe(u, r) - cost_at(g, r, fuel=0.0)) * GAS_EFFICIENCY / GJ_PER_MWH,
        GAS_PRICE,
    )
# Uganda: hydropower is cheaper than geothermal below 5.5%, but its capacity factor is 54%, against 90% for geothermal
# and the reactor. Geothermal is the main rival and hydropower is shown beside it.
for key, r in ((k, r) for k in ("mexico2004", "uzbekistan2026") for r in (0.05, 0.08, 0.10)):
    p = nuclear[key]
    add(
        key,
        "reactor price at which it ties with gas, US$ per kW",
        r,
        M.tie_capital(p, cost_at(RIVAL_INPUTS[key], r), r),
        p["occ"],
    )
for rival, plant in (("geothermal", RIVAL_INPUTS["uganda2022"]), ("hydropower", UGANDA_HYDRO)):
    for label, fuel in (("fuel as its formula uses it", nuclear["uganda2022"]["fuel"]), ("fuel as its table labels it", 7.0)):
        for r in (0.05, 0.08, 0.10):
            p = {**nuclear["uganda2022"], "fuel": fuel}
            add(
                "uganda2022",
                f"reactor price at which it ties with {rival}, US$ per kW; {label}",
                r,
                M.tie_capital(p, cost_at(plant, r), r),
                p["occ"],
            )
# A cheap loan often goes to the nuclear plant alone. The rival then stays at its printed cost, at the study's own rate.
for key, label, p in (
    ("uzbekistan2026", "", nuclear["uzbekistan2026"]),
    ("uganda2022", "; fuel as its formula uses it", nuclear["uganda2022"]),
    ("uganda2022", "; fuel as its table labels it", {**nuclear["uganda2022"], "fuel": 7.0}),
):
    alone = M.implied_rate(p, RIVAL_COST[key][1])
    add(
        key,
        "rate for nuclear alone at which it meets the rival's printed cost, %" + label,
        None,
        None if alone is None else 100 * alone,
        None,
    )
    add(key, "nuclear cost, US$ per MWh" + label, 0.0, M.lcoe(p, 0.0), None)
    add(key, "running cost of the reactor, US$ per MWh" + label, 0.0, M.lcoe({**p, "occ": 0}), None)
geothermal = RIVAL_INPUTS["uganda2022"]
level = M.implied_rate({**geothermal, "r": 0.05, "other": 0}, M.lcoe(nuclear["uganda2022"], 0.0))
add("uganda2022", "rate for geothermal at which it costs as much as nuclear at a zero rate, %", None, 100 * level, None)
# Mexico: both plants scaled to the costs that the study prints at 5, 8 and 10%
for r, own, gas in ((0.05, 22.66, 35.34), (0.08, 28.98, 37.49), (0.10, 33.69, 39.09)):
    p, q = nuclear["mexico2004"], RIVAL_INPUTS["mexico2004"]
    a, b = own / M.lcoe(p, r), gas / cost_at(q, r)
    t = M.solve(lambda x: a * M.lcoe(p, x) - b * cost_at(q, x), 0.0, 0.6)
    add(
        "mexico2004",
        f"rate at which it ties with gas if both are scaled to their printed costs at {100 * r:.0f}%, %",
        None,
        100 * t,
        None,
    )
T = pd.DataFrame(rows)
save(T, "turning_points.csv")
print(T.round(2).to_string())

# ---- inputs varied at random (capital, fuel and O&M +/-20%, output +/-10%); shares of draws are not probabilities
rng = np.random.default_rng(3)
rows = []
both_rebuilt = [k for k in MAIN if k in RIVAL_INPUTS and k in PLAIN and gap[k] <= 5]
for key in both_rebuilt + ["uzbekistan2026smr", "china2015"]:
    cs = M.cases(STUDIES[key])
    p = cs[len(cs) // 2]
    q = dict(RIVAL_INPUTS[key], r=p["r"], other=0)
    ties, prices = [], []
    for _ in range(4000):
        x = rng.uniform(0.8, 1.2, 5)
        cf = min(0.95, p["cf"] * rng.uniform(0.9, 1.1))
        pp = {**p, "occ": p["occ"] * x[0], "fuel": p["fuel"] * x[1], "om": p["om"] * x[2], "fom": p["fom"] * x[2], "cf": cf}
        qq = {**q, "occ": q["occ"] * x[3], "fuel": q["fuel"] * x[4]}
        ties.append(tie_rate(pp, qq))
        prices.append(M.tie_capital({**pp, "occ": p["occ"]}, M.lcoe(qq)))
    ties, prices = np.array(ties), np.array(prices)
    works = ties[ties >= 0]
    central = tie_rate(p, q)
    enough = len(works) > len(ties) / 2
    rows.append(
        dict(
            key=key,
            main_sample=key in MAIN,
            rival=RIVAL_COST[key][0],
            stated_pct=100 * p["r"],
            tie_rate_pct=None if central < 0 else 100 * central,
            share_of_draws_with_no_tie_pct=100 * (ties < 0).mean(),
            tie_rate_low90=100 * np.percentile(works, 5) if enough else None,
            tie_rate_high90=100 * np.percentile(works, 95) if enough else None,
            tie_price=M.tie_capital(p, M.lcoe(q)),
            tie_price_low90=max(0, np.percentile(prices, 5)),
            tie_price_high90=np.percentile(prices, 95),
            own_price=p["occ"],
            price_year=PRICE_YEAR[key],
        )
    )
save(pd.DataFrame(rows), "turning_points_spread.csv")

# ---- all studies: capital cost at which nuclear meets the rival's printed cost
rows = []
for key, s in STUDIES.items():
    name, rival = RIVAL_COST[key]
    cs, mult, occ, check = M.cases(s), [], [], []
    for i, p in enumerate(cs):
        x = rival[i] if isinstance(rival, tuple) else rival
        running = M.lcoe(p) - M.parts(p)["capital"]
        mult.append((x - running) / (p["target"] - running))
        occ.append(usd2024(key, p["occ"]))
        if key in RIVAL_INPUTS:
            check.append(100 * (M.lcoe(dict(RIVAL_INPUTS[key], r=p["r"], other=0)) / x - 1))
    m, o = float(np.median(mult)), float(np.median(occ))
    rows.append(
        dict(
            key=key,
            rival=name,
            nuclear=float(np.median([p["target"] for p in cs])),
            rival_cost=float(np.median(rival)),
            occ_2024usd=o,
            price_year=PRICE_YEAR[key],
            year_assumed=key in ASSUMED,
            capital_multiple_to_match=m if m > 0 else None,
            capital_to_match_2024usd=o * m if m > 0 else None,
            rival_rebuild_gap_pct=float(np.median(check)) if check else None,
        )
    )
save(pd.DataFrame(rows), "rival_distance.csv")
