"""What does the printed rate stand for in each finance model? Each study is tested on its own printed terms.

Exploratory: written after the first results were known. Writes finance_tests.csv, india_terms.csv, finance_real_nominal.csv,
bangladesh2020_at_10pct.csv and finance_readings.csv.
"""

import numpy as np
import pandas as pd

import model as M
from common import STUDIES, save

rows = []

# ---- Bangladesh 2020. Printed: 90% debt at 4%, tax 25%, rate 10%. Reading: 10% is the owners' return.
wacc = 0.9 * 0.04 * (1 - 0.25) + 0.1 * 0.10
for p in M.cases(STUDIES["bangladesh2020"]):
    rows.append(
        dict(
            key="bangladesh2020",
            test="after-tax cost of capital from its own loan terms",
            point=p["case"],
            rate_used_pct=100 * wacc,
            published=p["target"],
            rebuilt=M.lcoe(p, wacc),
            predicted=False,
        )
    )

# ---- Bangladesh 2026. The authors' deposited script: 12.65 billion dollars over 1,818 MW, spent at the end of 8 years.
p = {**M.cases(STUDIES["bangladesh2026"])[0], "occ": 12650 / 1.818, "idc": "yearend"}
rows.append(
    dict(
        key="bangladesh2026",
        test="capital and output of its deposited script",
        point="deterministic",
        rate_used_pct=5.0,
        published=73.33,
        rebuilt=M.lcoe(p),
        predicted=False,
    )
)
rows.append(
    dict(
        key="bangladesh2026",
        test="capital printed in the article, 5,800 per kW",
        point="its other printed base",
        rate_used_pct=5.0,
        published=64.07,
        rebuilt=M.lcoe({**p, "occ": 5800}),
        predicted=False,
    )
)

# ---- Bangladesh 2022. Two constants are set on the three printed costs at 6% inflation, first with the real rate,
#      then with the printed rate, and used to predict its costs at 3% and 10% inflation.
B22 = [
    ("WACC 8%", 0.08, 0.06, 74.0),
    ("base", 0.0926, 0.06, 93.6),
    ("WACC 12%", 0.12, 0.06, 148.1),
    ("inflation 3%", 0.0926, 0.03, 157.8),
    ("inflation 10%", 0.0926, 0.10, 43.8),
]
charge = lambda r: M.idc(r, "even", 7) * M.crf(r, 60)
real = lambda i, inflation: (1 + i) / (1 + inflation) - 1
for label, rate in (("one curve in the real rate", real), ("one curve in the printed rate", lambda i, inflation: i)):
    x = [rate(i, f) for _, i, f, _ in B22]
    A = np.array([[1, charge(v)] for v in x[:3]])
    a, b = np.linalg.lstsq(A, np.array([v[3] for v in B22[:3]]), rcond=None)[0]
    for n, (name, _, _, cost) in enumerate(B22):
        rows.append(
            dict(
                key="bangladesh2022",
                test=label,
                point=name,
                rate_used_pct=100 * x[n],
                published=cost,
                rebuilt=a + b * charge(x[n]),
                predicted=n >= 3,
            )
        )
T = pd.DataFrame(rows)
T["gap_pct"] = 100 * (T.rebuilt / T.published - 1)
save(T, "finance_tests.csv")
print(T.round(2).to_string())

# ---- India 2018. Its sensitivity table: low and high value of one input at a time, with the cost at each.
#      Every term is linear, so slope x base value is the size of the term, US$ per MWh.
#      The capital row already contains the equity and debt rows, so the three are never added up.
ROWS = {
    "capital cost, all terms that scale with it": ((1950, 107.9), (4050, 170.6), 3000),
    "return on equity": ((15.26, 128.1), (31.70, 150.4), 23.48),
    "cost of debt": ((5.20, 135.1), (10.80, 143.4), 8.0),
    "plant O&M": ((0.55, 133.3), (1.15, 145.4), 0.85),
    "fuel": ((0.42, 136.9), (0.88, 141.9), 0.65),
}
size = {k: (hi[1] - lo[1]) / (hi[0] - lo[0]) * b for k, (lo, hi, b) in ROWS.items()}
k = list(ROWS)
size["equity and debt rows together"] = size[k[1]] + size[k[2]]
size["capital row less the equity and debt rows"] = size[k[0]] - size[k[1]] - size[k[2]]
d = pd.DataFrame([dict(term=n, usd_per_mwh=v, share_of_139_3_pct=100 * v / 139.3) for n, v in size.items()])
q = M.cases(STUDIES["india2018"])[0]
annuity = [
    dict(
        term=f"for comparison: annuity on {occ:,.0f} per kW at 10.19%, {how}",
        usd_per_mwh=occ * M.idc(0.1019, mode, 5) * M.crf(0.1019, 60) / (8.76 * 0.85),
    )
    for occ in (3000, q["occ"])
    for mode, how in (("none", "no construction interest"), ("even", "with construction interest"))
]
d = pd.concat([d, pd.DataFrame(annuity)], ignore_index=True)
save(d, "india_terms.csv")
print(d.round(1).to_string())

# ---- the printed rate taken as nominal, with the inflation that the study uses
rows = []
for key, i, inflation in (
    ("bangladesh2020", 0.10, 0.02),
    ("bangladesh2020", 0.10, 0.06),
    ("bangladesh2022", 0.0926, 0.06),
    ("india2018", 0.1019, 0.03),
):
    p, r = M.cases(STUDIES[key])[0], real(i, inflation)
    rows.append(
        dict(
            key=key,
            printed_pct=100 * i,
            inflation_pct=100 * inflation,
            real_pct=100 * r,
            implied_pct=100 * M.implied_rate(p, p["target"]),
            ratio_at_printed=M.lcoe(p, i) / p["target"],
            ratio_at_real=M.lcoe(p, r) / p["target"],
            ratio_no_construction_interest=M.lcoe(p, i, idc="none") / p["target"],
        )
    )
save(pd.DataFrame(rows), "finance_real_nominal.csv")

# ---- Bangladesh 2020: the plain formula at the printed 10%, case by case, with and without construction interest
d = pd.DataFrame(
    [
        dict(
            case=p["case"],
            capacity_factor=p["cf"],
            published=p["target"],
            at_10pct=M.lcoe(p, 0.10),
            at_10pct_no_construction_interest=M.lcoe(p, 0.10, idc="none"),
        )
        for p in M.cases(STUDIES["bangladesh2020"])
    ]
)
d["ratio"], d["ratio_no_construction_interest"] = d.at_10pct / d.published, d.at_10pct_no_construction_interest / d.published
save(d, "bangladesh2020_at_10pct.csv")
print(d.round(2).to_string())

# ---- how far the implied rate moves with the reading of construction spending
PROFILES = {  # share of overnight cost by year, as printed; Bangladesh 2022 labels years 7 to 0
    "india2018": (0.10, 0.25, 0.30, 0.25, 0.10),
    "bangladesh2022": (0.0, 0.06, 0.10, 0.20, 0.20, 0.25, 0.10, 0.09),
}
rows = []
for key, profile in PROFILES.items():
    p = M.cases(STUDIES[key])[0]
    for reading, c in (
        ("even spending (used)", {}),
        ("no construction interest", dict(idc="none")),
        ("its printed profile, spent at the start of each year", dict(idc="profile_applied", profile=profile)),
        ("its printed profile, spent at the end of each year", dict(idc="profile", profile=profile)),
    ):
        q = {**p, **c}
        rows.append(
            dict(
                key=key,
                reading=reading,
                implied_pct=100 * M.implied_rate(q, p["target"]),
                rebuilt_over_published=M.lcoe(q) / p["target"],
            )
        )
save(pd.DataFrame(rows), "finance_readings.csv")
print(pd.DataFrame(rows).round(2).to_string())
