"""One reactor under the loan terms that vendor countries have offered. Illustrative.

The reactor is Uzbekistan 2026, with its own cost, build time, life and output. The loan is drawn evenly over construction,
interest is added to it until start-up, and it is repaid in equal yearly instalments. The rest of the cost is paid by owners
who want OWNERS (real) on their money. The result is the constant real price that gives them exactly that.
Loan rates are nominal, in dollars, and are deflated at INFLATION. Fees, insurance, tax and exchange rates are left out.
Writes vendor_finance.csv, vendor_finance_checks.csv and bangladesh2020_loan_schedule.csv.
"""

import numpy as np
import pandas as pd

import model as M
from common import DATA, STUDIES, save
from rivals import RIVAL_COST

OWNERS, INFLATION = 0.10, 0.02
CHINA = [(3.6181512, 0.02), (0.3828488, 0.02), (0.43, 0.01), (2.25, 0.06)]  # billion dollars, rate


def real(nominal, inflation=INFLATION):
    return (1 + nominal) / (1 + inflation) - 1


def price(p, share, rate, years, owners=OWNERS, inflation=INFLATION, steps=2000):
    """Real cost per MWh when `share` of the overnight cost is lent at `rate` (nominal) and repaid over `years`."""
    before_start = p["build"] * (1 - (np.arange(steps) + 0.5) / steps)
    equity = p["occ"] * (1 - share) * np.mean((1 + owners) ** before_start)
    debt = p["occ"] * share * np.mean((1 + real(rate, inflation)) ** before_start)
    year = np.arange(1, years + 1)
    service = np.sum(debt * M.crf(rate, years) / (1 + inflation) ** year / (1 + owners) ** year)
    energy = M.HOURS * p["cf"] * np.sum((1 + owners) ** -np.arange(1.0, p["life"] + 1))
    q = M.parts(p, owners)
    return (equity + service) / energy + q["decom"] + q["fixed"] + q["running"]


u = M.cases(STUDIES["uzbekistan2026"])[0]
same = 1.10 * (1 + INFLATION) - 1  # a loan as dear as the owners' money must give the plain cost, whatever its length
assert all(abs(price(u, 0.85, same, n) - M.lcoe(u, OWNERS)) < 0.01 for n in (5, 22, 40))

china = sum(a * r for a, r in CHINA) / sum(a for a, _ in CHINA)
terms = pd.read_csv(DATA / "vendor_terms.csv", encoding="utf-8-sig")
terms["nominal_rate"] = [china if r == "mix" else float(r) for r in terms.nominal_rate]
rows = [
    dict(
        package="No vendor loan",
        share=0.0,
        nominal_pct=None,
        years=None,
        cost=M.lcoe(u, OWNERS),
        equivalent_rate_pct=100 * OWNERS,
        blended_rate_pct=100 * OWNERS,
        cost_if_blend_lasted_for_life=M.lcoe(u, OWNERS),
        cost_owners_5pct=M.lcoe(u, 0.05),
        cost_owners_12pct=M.lcoe(u, 0.12),
    )
]
for t in terms.itertuples():
    a = (t.share_of_cost, t.nominal_rate, t.repayment_years)
    blend = t.share_of_cost * real(t.nominal_rate) + (1 - t.share_of_cost) * OWNERS
    cost = price(u, *a)
    rows.append(
        dict(
            package=t.package,
            share=t.share_of_cost,
            nominal_pct=100 * t.nominal_rate,
            years=t.repayment_years,
            cost=cost,
            equivalent_rate_pct=100 * M.implied_rate(u, cost),
            blended_rate_pct=100 * blend,
            cost_if_blend_lasted_for_life=M.lcoe(u, blend),
            cost_owners_5pct=price(u, *a, owners=0.05),
            cost_owners_12pct=price(u, *a, owners=0.12),
        )
    )
T = pd.DataFrame(rows)
save(T, "vendor_finance.csv")
print(T.round(1).to_string())

# ---- how low can a loan bring this reactor? And the effect of the inflation assumption
rows = [
    dict(
        check=f"interest-free loan for {100 * s:.0f}% of cost over {n} years, owners at {100 * o:.0f}%",
        cost=price(u, s, 1e-9, n, owners=o),
    )
    for s, n in ((0.85, 22), (0.90, 20), (0.90, 30))
    for o in (0.05, 0.10)
]
rows += [
    dict(
        check=f"{t.package}, inflation {100 * i:.0f}%",
        cost=price(u, t.share_of_cost, t.nominal_rate, t.repayment_years, inflation=i),
    )
    for t in terms.itertuples()
    for i in (0.0, 0.03)
]
rows.append(dict(check="gas, the rival's printed cost", cost=RIVAL_COST["uzbekistan2026"][1]))
save(pd.DataFrame(rows), "vendor_finance_checks.csv")
print(pd.DataFrame(rows).round(1).to_string())

# ---- Bangladesh 2020: does its 4% loan, repaid on schedule, give its published costs?
# The study does not say how tax and inflation enter its rate, and the owners' 10% is an assumption, so every combination is run.
rows = []
for tax in ("before tax", "after tax"):
    rate = 0.04 * (0.75 if tax == "after tax" else 1)  # the study's 25% tax
    for years in (20, 28):
        for owners_are, inflation in (("real", 0.0), ("real", 0.02), ("nominal", 0.02)):
            owners = OWNERS if owners_are == "real" else real(OWNERS, inflation)
            for p in M.cases(STUDIES["bangladesh2020"]):
                cost = price(p, 0.9, rate, years, owners=owners, inflation=inflation)
                rows.append(
                    dict(
                        case=p["case"],
                        loan_rate_pct=100 * rate,
                        loan_rate_is=tax,
                        repayment_years=years,
                        owners_10pct_is=owners_are,
                        inflation_pct=100 * inflation,
                        published=p["target"],
                        cost=cost,
                        gap_pct=100 * (cost / p["target"] - 1),
                    )
                )
B = pd.DataFrame(rows)
save(B, "bangladesh2020_loan_schedule.csv")
print(
    B.groupby(["loan_rate_is", "repayment_years", "owners_10pct_is", "inflation_pct"])
    .gap_pct.agg(["min", "max"])
    .round(1)
    .to_string()
)
