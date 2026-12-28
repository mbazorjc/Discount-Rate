"""Rebuild every published cost, solve for the implied rate, grade the plain studies.

Writes rebuilt_costs.csv, rebuilt_costs_initial.csv, implied_rates.csv, reproduction_grades.csv.
"""

import pandas as pd

from common import PLAIN_ALL, STUDIES, cost_gap, rebuild, save, summarize
from inputs_initial import STUDIES as INITIAL

final = rebuild(STUDIES)
save(final, "rebuilt_costs.csv")
save(rebuild(INITIAL), "rebuilt_costs_initial.csv")
save(summarize(final), "implied_rates.csv")


def switches(key):
    """Single changes of convention, to see whether one of them would close a gap."""
    s, out = STUDIES[key], {}
    if s["idc"] != "none":
        out["no construction interest"] = dict(idc="none")
        out["year-end spending"] = dict(idc="yearend")
    out["net output 5% lower"] = dict(net=0.95)
    if s.get("decom"):
        out["decommissioning out"] = dict(decom=0)
    if key == "colombia2025b":
        out["decommissioning in"] = dict(decom=187.74e3 / 206.805)
    if key == "indonesia2021":
        out["decommissioning out"] = dict(other=0.0)
    return out


rows = []
for key in PLAIN_ALL:
    gap = cost_gap(key)
    changed = {name: cost_gap(key, **c) for name, c in switches(key).items()}
    row = dict(key=key, gap_pct=gap)
    for tol in (2, 5, 10):
        closing = [n for n, x in changed.items() if x <= tol]
        row[f"grade_{tol}pct"] = (
            "reproduced" if gap <= tol else "reconcilable: " + ", ".join(closing) if closing else "not reconciled"
        )
    row.update({"switch: " + n: x for n, x in changed.items()})
    rows.append(row)
save(pd.DataFrame(rows), "reproduction_grades.csv")
print(summarize(final).round(2).to_string())
