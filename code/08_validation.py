"""Validation of the equations, the 5% line, the turning points, the decisions made after results, and the vendor-loan model.

Added after the other results. Writes the validation_*.csv files behind the supplementary material.
"""

import importlib
import math

import numpy as np
import pandas as pd

import model as M
from common import MAIN, RESULTS, STUDIES, cost_gap, expectation, rebuild, save, summarize
from inputs_initial import STUDIES as INITIAL
from rivals import RIVAL_COST, RIVAL_INPUTS

vendor = importlib.import_module("07_vendor_finance")
REPRODUCED = ["uganda2022", "vietnam2026", "mexico2004", "uzbekistan2026"]
allc = [p | {"key": k} for k in MAIN for p in M.cases(STUDIES[k])]

# ---- 1. Equations 1 and 2 against dated cash flows, and uniqueness of the implied rate
print("1. EQUATIONS")
rows = []
GL_X, GL_W = np.polynomial.legendre.leggauss(60)


def spending(p):
    """(years before start-up, share of overnight cost) of every payment, by the study's own spending rule."""
    if p["idc"] == "none":
        return np.array([0.0]), np.array([1.0])
    if p["idc"] == "profile_applied":
        n = len(p["profile"])
        return np.arange(n, 0, -1.0), np.array(p["profile"])
    b = p["build"]
    t = b * (GL_X + 1) / 2
    if p["idc"] == "scurve":
        return t, GL_W * b / 2 * math.pi / (2 * b) * np.sin(math.pi * t / b)
    assert p["idc"] == "even", p["idc"]
    return t, GL_W / 2


for p in allc:
    r, price = p["r"], M.lcoe(p)
    t, w = spending(p)
    year = np.arange(1, p["life"] + 1)
    mwh = M.HOURS * p["cf"] * p.get("net", 1.0)
    income = (price - p["om"] - p["fuel"] - p.get("other", 0)) * mwh - p["fom"]
    invested = p["occ"] * np.sum(w * (1 + r) ** t)
    npv = np.sum(income * (1 + r) ** -year) - invested - p.get("decom", 0) * (1 + r) ** -p["life"]
    grid = np.array([M.lcoe(p, x) for x in np.linspace(0, 1, 1001)])
    rows.append(
        dict(
            key=p["key"],
            case=p["case"],
            corner=p["corner"],
            shares_add_to=w.sum(),
            npv_over_investment_ppb=1e9 * npv / invested,
            rises_with_rate_0_to_100pct=bool((np.diff(grid) > 0).all()),
            implied_rate_error_points=100 * abs(M.implied_rate(p, price) - r),
        )
    )
V1 = pd.DataFrame(rows)
save(V1, "validation_equations.csv")
print(
    len(V1),
    "cases; largest |NPV|/investment %.1e" % (V1.npv_over_investment_ppb.abs().max() / 1e9),
    "| cost rises with the rate in all:",
    V1.rises_with_rate_0_to_100pct.all(),
    "| largest round-trip error, points %.1e" % V1.implied_rate_error_points.max(),
    "| shares",
    V1.shares_add_to.min(),
    V1.shares_add_to.max(),
)

# ---- 2. Why 5%: what it means on the rate, what an unprinted timing convention costs, and where the gaps fall
print("2. THE 5% LINE")
R = rebuild({k: STUDIES[k] for k in MAIN})
rows = []
for k in MAIN:
    p, g = M.cases(STUDIES[k])[0], R[R.key == k]
    # how far the rate moves when the cost is 5% higher or lower, every other input held
    shifts = [100 * abs(M.implied_rate(c, x * M.lcoe(c)) - c["r"]) for c in M.cases(STUDIES[k]) for x in (0.95, 1.05)]
    timing = 100 * (M.lcoe(p, idc="even") / M.lcoe(p, idc="yearend") - 1) if p["idc"] == "even" else None
    rows.append(
        dict(
            key=k,
            cls=STUDIES[k]["cls"],
            cost_gap_pct=cost_gap(k),
            median_cost_gap_pct=g.gap_pct.abs().median(),
            one_point_moves_cost_pct=g.one_point_pct.median(),
            five_pct_in_rate_points=min(shifts),
            five_pct_in_rate_points_high=max(shifts),
            timing_convention_pct=timing,
        )
    )
V2 = pd.DataFrame(rows)
save(V2, "validation_threshold.csv")
print(V2.round(2).to_string())
chance = pd.read_csv(RESULTS / "chance_matches.csv", encoding="utf-8-sig")
c5 = float(chance[(chance["sample"] == "main") & (chance.tolerance_pct == 5)].chance_pct.iloc[0]) / 100
other = pd.read_csv(RESULTS / "other_printed_costs.csv", encoding="utf-8-sig")
other = other[other.key.isin(REPRODUCED)].gap_pct.abs()
gaps = V2[V2.cls == "plain"].median_cost_gap_pct
rows = [
    dict(line_pct=x, plain_reproduced=int((gaps <= x).sum()), other_costs_within=int((other <= x).sum()), other_costs=len(other))
    for x in (0.5, 1, 2, 3, 3.5, 4, 5, 7.5, 10, 12, 15)
]
save(pd.DataFrame(rows), "validation_threshold_lines.csv")
print(pd.DataFrame(rows).to_string())
four = sum(math.comb(7, j) * c5**j * (1 - c5) ** (7 - j) for j in range(4, 8))
print("chance of 4 or more of 7 at %.4f a study: %.1e" % (c5, four))

# ---- 3. Turning points: the difference in cost, its sign over 0 to 60%, and a band as wide as the reproduction line
print("3. TURNING POINTS")
rows = []
grid = np.linspace(0, 0.60, 6001)
for key, label, fuel in (
    ("mexico2004", "", None),
    ("uzbekistan2026", "", None),
    ("uganda2022", "fuel as its formula uses it", None),
    ("uganda2022", "fuel as its table labels it", 7.0),
):
    p = M.cases(STUDIES[key])[0]
    p = p if fuel is None else {**p, "fuel": fuel}
    q = {**RIVAL_INPUTS[key], "r": p["r"], "other": 0}
    x = np.array([M.lcoe(p, r) / M.lcoe(q, r) for r in grid])
    root = M.solve(lambda r: M.lcoe(p, r) - M.lcoe(q, r), 0.0, 0.60)
    edge = lambda level: M.solve(lambda r: M.lcoe(p, r) - level * M.lcoe(q, r), 0.0, 0.60)
    price = lambda level: M.tie_capital(p, level * M.lcoe(q))
    rows.append(
        dict(
            key=key,
            reading=label,
            ratio_at_zero=x[0],
            smallest_ratio=x.min(),
            rate_of_smallest_pct=100 * grid[x.argmin()],
            sign_changes=int((np.diff(np.sign(x - 1)) != 0).sum()),
            turning_rate_pct=None if root is None else 100 * root,
            band_low_pct=None if root is None else 100 * edge(0.95),
            band_high_pct=None if root is None else 100 * edge(1.05),
            both_off_low_pct=None if root is None else 100 * edge(0.95 / 1.05),
            both_off_high_pct=None if root is None else 100 * edge(1.05 / 0.95),
            own_rate_pct=100 * p["r"],
            turning_price=price(1),
            price_band_low=price(0.95),
            price_band_high=price(1.05),
            own_price=p["occ"],
        )
    )
V3 = pd.DataFrame(rows)
save(V3, "validation_turning_points.csv")
print(V3.round(3).T.to_string())

# ---- 4. Decisions made after results were seen: each one undone on its own
print("4. DECISIONS AFTER RESULTS")
main = {k: STUDIES[k] for k in MAIN}
rows = []


def outcome(name, studies, key=None):
    s = summarize(rebuild(studies))
    e = expectation(s)
    g = lambda st: None if key is None else rebuild({key: st[key]}).gap_pct.abs().median()
    i = lambda st: None if key is None else rebuild({key: st[key]}).implied_pct.median()
    rows.append(
        dict(
            change_undone=name,
            gap_before_pct=g(studies),
            gap_after_pct=None if key is None else g(STUDIES),
            implied_before_pct=i(studies),
            implied_after_pct=None if key is None else i(STUDIES),
            plain_outside=f"{e['plain_outside']} of {e['plain_comparable']}",
            finance_outside=f"{e['finance_outside']} of {e['finance_comparable']}",
            plain_reproduced=int(sum(cost_gap_of(studies, k) <= 5 for k in studies if studies[k]["cls"] == "plain")),
        )
    )


def cost_gap_of(studies, k):
    d = rebuild({k: studies[k]})
    return d.gap_pct.abs().max() if d.corner.nunique() > 1 else d.gap_pct.abs().median()


outcome("none (as reported)", main)
for k in ("mexico2004", "indonesia2021", "india2018"):
    outcome(k + ": first reading", {**main, k: INITIAL[k]}, k)
outcome("china2015: first reading (all 16 studies)", {**STUDIES, "china2015": INITIAL["china2015"]}, "china2015")
outcome("all four (main sample)", {k: INITIAL[k] for k in MAIN})
outcome("restriction to journal and conference papers", STUDIES)
V4 = pd.DataFrame(rows)
save(V4, "validation_decisions.csv")
print(V4.round(2).to_string())

# ---- 5. Bangladesh 2026: two capital bases, two printed costs
print("5. BANGLADESH 2026")
b = M.cases(STUDIES["bangladesh2026"])[0]
total = 12650 / 1.818
rows = []
for base, occ in (
    ("5,800 US$/kW, printed in the article", 5800.0),
    ("12.65 billion US$ over 1,818 MW, in the deposited script", total),
):
    q = {**b, "occ": occ, "idc": "yearend"}
    m = M.parts(q)
    for printed in (64.07, 73.33):
        rows.append(
            dict(
                capital_base=base,
                capital_per_kw=occ,
                printed_cost=printed,
                rebuilt_at_5pct=M.lcoe(q),
                gap_pct=100 * (M.lcoe(q) / printed - 1),
                implied_rate_pct=100 * M.implied_rate(q, printed),
                capital_part=m["capital"],
                other_parts=M.lcoe(q) - m["capital"],
            )
        )
V5 = pd.DataFrame(rows)
save(V5, "validation_bangladesh2026.csv")
print(V5.round(2).to_string())
pv = 5800 * 1818e3 / 1e9 * (1 - 1.05**-8) / 0.05 / 8
print("5,800 per kW on 1,818 MW, spent at the end of 8 years, worth at the start at 5%%: %.3f billion (printed: 8.52)" % pv)
rng, n = np.random.default_rng(1), 400_000
pert = lambda a, m, c: a + (c - a) * rng.beta(1 + 4 * (m - a) / (c - a), 1 + 4 * (c - m) / (c - a), n)
tri = lambda a, m, c: rng.triangular(a, m, c, n)
r, occ, cf = rng.uniform(0.03, 0.07, n), tri(5200, 5800, 6500), pert(0.85, 0.90, 0.92)
run = (
    pert(6.5, 8.1, 14.5)
    + pert(0.95, 1.1, 1.4)
    + pert(4.5, 6.0, 7.5)
    + tri(0.2, 0.4, 0.6)
    + tri(0.4, 0.8, 1.2)
    + tri(0.5, 1.0, 1.5)
)
decom = tri(468, 696, 975)
rows = []
for base, scale in (("article", 1.0), ("script", total / 5800)):
    a = r / (1 - (1 + r) ** -60)
    x = (occ * scale * ((1 + r) ** 8 - 1) / (8 * r) * a + decom * (1 + r) ** -60 * a) / (M.HOURS * cf) + run
    rows.append(dict(capital_base=base, mean=x.mean(), p5=np.percentile(x, 5), p95=np.percentile(x, 95), printed_mean=84.26))
save(pd.DataFrame(rows), "validation_bangladesh2026_draws.csv")
print(pd.DataFrame(rows).round(1).to_string())

# ---- 6. The vendor-loan model, rebuilt as a dated nominal cash flow for lender and owners
print("6. VENDOR LOANS")
u, OWN, INF = vendor.u, vendor.OWNERS, vendor.INFLATION


def irr(times, flows):
    f = lambda i: np.sum(flows * (1 + i) ** -times)
    found = M.solve(f, 1e-6, 1.0)
    return float("nan") if found is None else found


def ledger(price, share, rate, years, own=OWN, inf=INF, per_year=1, equal_principal=False, months=1200):
    """Nominal cash flows per kW. Draws over construction, a loan balance period by period, and what is left for the owners."""
    b, life = u["build"], u["life"]
    t = -b + b * (np.arange(months) + 0.5) / months  # time 0 is start-up
    cost = u["occ"] / months * (1 + inf) ** t
    owed = np.sum(share * cost * (1 + rate) ** -t)
    start, period_rate, n = owed, (1 + rate) ** (1 / per_year) - 1, years * per_year
    pay_t, pay = [], []
    level = start * M.crf(period_rate, n)
    for k in range(1, n + 1):
        interest = owed * period_rate
        amount = start / n + interest if equal_principal else level
        owed += interest - amount
        pay_t.append(k / per_year)
        pay.append(amount)
    y = np.arange(1, life + 1)
    mwh = M.HOURS * u["cf"]
    cash = ((price - u["om"] - u["fuel"] - u.get("other", 0)) * mwh - u["fom"]) * (1 + inf) ** y
    end = u.get("decom", 0) * (1 + inf) ** life
    times = np.r_[t, y, life, pay_t]
    owners = np.r_[-(1 - share) * cost, cash, -end, -np.array(pay)]
    lender = irr(np.r_[t, pay_t], np.r_[-share * cost, pay])
    service = np.array([sum(a for s, a in zip(pay_t, pay) if j - 1 < s <= j) for j in range(1, years + 1)])
    cover = cash[:years] / service
    llcr = np.sum(cash[:years] * (1 + rate) ** -y[:years]) / start
    return dict(
        owners_real_return_pct=100 * ((1 + irr(times, owners)) / (1 + inf) - 1),
        lender_return_pct=100 * lender,
        left_owing=owed / start,
        dscr_first=cover[0],
        dscr_last=cover[-1],
        llcr=llcr,
        npv=np.sum(owners * ((1 + own) * (1 + inf)) ** -times),
    )


def price_from_ledger(*a, own=OWN, inf=INF, **k):
    return M.solve(lambda c: ledger(c, *a, own=own, inf=inf, **k)["npv"], 0.0, 400.0, 1e-9)


rows, plain = [], M.lcoe(u, OWN)
for t in vendor.terms.itertuples():
    a = (t.share_of_cost, t.nominal_rate, t.repayment_years)
    model = vendor.price(u, *a)
    f = ledger(model, *a)
    before = u["build"] * (1 - (np.arange(2000) + 0.5) / 2000)
    y = np.arange(1, a[2] + 1)
    drawn = u["occ"] * a[0] * np.mean((1 + OWN) ** before)
    owed = u["occ"] * a[0] * np.mean((1 + vendor.real(a[1])) ** before)
    repaid = np.sum(owed * M.crf(a[1], a[2]) / (1 + INF) ** y / (1 + OWN) ** y)
    energy = M.HOURS * u["cf"] / M.crf(OWN, u["life"])
    rows.append(
        dict(
            package=t.package,
            model=model,
            from_ledger=price_from_ledger(*a),
            plain_less_value_of_loan=plain - (drawn - repaid) / energy,
            value_of_loan_pct_of_draws=100 * (1 - repaid / drawn),
            **{k: v for k, v in f.items() if k != "npv"},
            equal_principal_half_yearly=price_from_ledger(*a, per_year=2, equal_principal=True),
            one_point_dearer=vendor.price(u, a[0], a[1] + 0.01, a[2]),
            two_points_dearer=vendor.price(u, a[0], a[1] + 0.02, a[2]),
            price_for_first_year_cover_1_3=M.solve(lambda c: ledger(c, *a)["dscr_first"] - 1.3, 0.0, 400.0),
            fee_5pct_of_loan=model + 0.05 * drawn / energy,
        )
    )
V6 = pd.DataFrame(rows)
save(V6, "validation_vendor.csv")
print(V6.round(3).T.to_string())
four_loans = [vendor.price(u, 0.82 * x / sum(z for z, _ in vendor.CHINA), i, 12) - plain for x, i in vendor.CHINA]
limits = [
    ("no loan", vendor.price(u, 0.0, 0.05, 22), plain),
    ("loan as dear as the owners' return, 22 years", vendor.price(u, 0.85, vendor.same, 22), plain),
    (
        "loan for all of the cost, owners at the loan's real rate of 4%, 60 years",
        vendor.price(u, 1.0, 1.04 * (1 + INF) - 1, 60, owners=0.04),
        M.lcoe(u, 0.04),
    ),
    ("the study's own cost at 4%, as printed", M.lcoe(u, 0.04), 65.9),
    (
        "China's four loans one by one, against their average rate",
        plain + sum(four_loans),
        vendor.price(u, 0.82, vendor.china, 12),
    ),
]
L = pd.DataFrame([dict(limit=n, model=a, should_be=b, difference_pct=100 * (a / b - 1)) for n, a, b in limits])
save(L, "validation_vendor_limits.csv")
print(L.round(3).to_string())
names, rows = list(vendor.terms.package), []
for own in np.arange(0.05, 0.1201, 0.01):
    for inf in (0.0, 0.01, 0.02, 0.03):
        c = [
            vendor.price(u, t.share_of_cost, t.nominal_rate, t.repayment_years, owners=own, inflation=inf)
            for t in vendor.terms.itertuples()
        ]
        rows.append(
            dict(
                owners_pct=100 * own,
                inflation_pct=100 * inf,
                none=M.lcoe(u, own),
                **dict(zip(names, c)),
                equivalent_low=100 * M.implied_rate(u, min(c)),
                equivalent_high=100 * M.implied_rate(u, max(c)),
            )
        )
G = pd.DataFrame(rows)
G["cheapest"] = G[names].idxmin(axis=1)
G["same_order_as_reported"] = [list(np.argsort(g)) == list(np.argsort(V6.model.values)) for g in G[names].values]
G["any_reaches_gas"] = G[names].min(axis=1) <= RIVAL_COST["uzbekistan2026"][1]
G["all_cheaper_than_no_loan"] = G[names].max(axis=1) < G["none"]
save(G, "validation_vendor_grid.csv")
print(
    len(G),
    "pairs; same order:",
    G.same_order_as_reported.sum(),
    "| reaches gas:",
    G.any_reaches_gas.sum(),
    "| lowest cost %.1f" % G[names].min().min(),
    "| all cheaper than no loan:",
    G.all_cheaper_than_no_loan.sum(),
)
print(G.cheapest.value_counts().to_string())

assert (
    V1.npv_over_investment_ppb.abs().max() < 1
    and V1.rises_with_rate_0_to_100pct.all()
    and V1.implied_rate_error_points.max() < 1e-6
)
assert (V6.model / V6.from_ledger - 1).abs().max() < 2e-4 and (V6.model / V6.plain_less_value_of_loan - 1).abs().max() < 1e-6
assert (V6.owners_real_return_pct - 100 * OWN).abs().max() < 0.01 and V6.left_owing.abs().max() < 1e-9
