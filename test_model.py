"""Tests of the cost model against hand calculations and explicit cash flows: python test_model.py"""

import model as M
from inputs import STUDIES

assert abs(M.crf(0, 40) - 1 / 40) < 1e-15 and abs(M.crf(1e-6, 40) - 1 / 40) < 1e-6  # zero rate: 1/n
assert abs(M.crf(0.10, 60) - 0.1003295) < 1e-6  # by hand: 1.1 ** 60 = 304.4816
simple = dict(r=0.1, occ=1000, fom=0, om=0, fuel=0, cf=1.0, life=10, idc="none")
assert abs(M.lcoe(simple) - 1000 * 0.16274539 / 8.76) < 1e-4


def from_cash_flows(p, r, steps=20000):
    """Levelized cost from dated spending and output, without the closed-form expressions."""
    b, n = p["build"], p["life"]
    capital = sum(p["occ"] / steps * (1 + r) ** (b * (1 - (i + 0.5) / steps)) for i in range(steps))
    discounted_years = sum((1 + r) ** -t for t in range(1, n + 1))
    lump = (capital + p.get("decom", 0) * (1 + r) ** -n) / (8.76 * p["cf"] * discounted_years)
    return lump + p["fom"] / (8.76 * p["cf"]) + p["om"] + p["fuel"] + p.get("other", 0)


u = M.cases(STUDIES["uzbekistan2026smr"])[1]
assert abs(from_cash_flows(u, 0.07) - M.lcoe(u)) < 1e-4
for s in STUDIES.values():
    for p in M.cases(s):
        cost = M.lcoe(p)
        assert abs(sum(M.parts(p).values()) - cost) < 1e-9 and M.lcoe(p, 0.05) < M.lcoe(p, 0.06)
        assert abs(M.implied_rate(p, cost) - p["r"]) < 1e-8 and abs(M.tie_capital(p, cost) - p["occ"]) < 1e-6
print("all tests pass")
