"""The expectation set in advance, in the main sample and under other samples and readings; chance matches.

Writes expectation.csv, expectation_all_studies.csv, rebuilt_over_published.csv, chance_matches.csv.
"""

import itertools
import math

import pandas as pd

import model as M
from common import FINANCE, MAIN, PLAIN, PLAIN_ALL, REVIEWED, STUDIES, cost_gap, expectation, rebuild, save, summarize
from inputs_initial import STUDIES as INITIAL

ALL, ALL0 = rebuild(STUDIES), rebuild(INITIAL)
U, U0 = summarize(ALL), summarize(ALL0)
even_if_stated = lambda p: "even" if p.get("build") else "none"
year_end = lambda p: "yearend" if p.get("build") and p["idc"] != "none" else p["idc"]
main_studies = {k: STUDIES[k] for k in MAIN}
UM = U[U.key.isin(MAIN)]

# ---- main sample
rows = []
add = lambda name, u: rows.append(dict(sample_or_reading=name, **expectation(u)))
add("MAIN: journal and conference papers", UM)
add("main, first run", U0[U0.key.isin(MAIN)])
add("all 16 studies", U)
add("all 16 studies, first run", U0)
add("journal papers only, no conference", UM[UM.key != "mexico2004"])
add("main plus the 2026 Uzbek small-reactor paper", U[U.key.isin(MAIN + ["uzbekistan2026smr"])])
for line in (0.5, 1.5, 2, 3):
    add(f"main, line at {line} points", summarize(ALL[ALL.key.isin(MAIN)], line))
for name, c in (
    ("no construction interest", dict(idc="none")),
    ("year-end spending", dict(idc=year_end)),
    ("even spending wherever build time is stated", dict(idc=even_if_stated)),
    ("net output 5% lower", dict(net=0.95)),
):
    add("main, " + name, summarize(rebuild(main_studies, **c)))
for k in MAIN:
    add("main without " + k, UM[UM.key != k])
save(pd.DataFrame(rows), "expectation.csv")
print(pd.DataFrame(rows).to_string())

# ---- all 16 studies, other readings
rows = []


def reading(key, **c):
    return summarize(rebuild({**STUDIES, key: {**STUDIES[key], **c}}))


add("all studies", U)
add("first run", U0)
for line in (0.5, 2):
    add(f"line at {line} points", summarize(ALL, line))
add("no construction interest anywhere", summarize(rebuild(STUDIES, idc=lambda p: "none")))
add("even spending wherever build time is stated", summarize(rebuild(STUDIES, idc=even_if_stated)))
add("only rates called real", U[(U.cls == "finance") | U.key.isin([k for k, s in STUDIES.items() if s["basis"] == "real"])])
add("Mexico 2004: printed formula in place of printed components", reading("mexico2004", idc="profile"))
add("Uganda 2022: fuel as labelled", reading("uganda2022", fuel=7.0))
add("Indonesia 2023: decommissioning at 10 per MWh", reading("indonesia2023", other=11.0))
add("Indonesia 2021: 5% own use taken off output", reading("indonesia2021", net=0.95))
add("Indonesia 2021: waste added", reading("indonesia2021", other=2.0))
add("Bangladesh 2022: no construction interest", reading("bangladesh2022", idc="none"))
add("Bangladesh 2026: 12.65 billion over 2,400 MW", reading("bangladesh2026", occ=12650 / 2.4))
save(pd.DataFrame(rows), "expectation_all_studies.csv")

# ---- what the plain formula gives at the printed rate, over the published cost
Q = ALL[ALL.key.isin(MAIN)].assign(ratio=lambda d: d.rebuilt / d.target)
Q = Q.groupby(["cls", "key"], sort=False).ratio.agg(["median", "min", "max"]).reset_index()
save(Q, "rebuilt_over_published.csv")


# ---- how often would one study's rebuilt cost match another study's published cost?
def chance(keys, tol):
    hits = []
    for a, b in itertools.permutations(keys, 2):
        costs, targets = [M.lcoe(p) for p in M.cases(STUDIES[a])], [c["target"] for c in STUDIES[b]["cases"]]
        hits.append(sum(abs(x / t - 1) <= tol for x in costs for t in targets) / (len(costs) * len(targets)))
    return sum(hits) / len(hits)


gaps = {k: cost_gap(k) for k in PLAIN_ALL}
rows = []
for sample, plain, everyone in (("main", PLAIN, MAIN), ("all 16", PLAIN_ALL, list(STUDIES))):
    for tol in (0.02, 0.05, 0.10):
        rows.append(
            dict(
                sample=sample,
                tolerance_pct=100 * tol,
                reproduced=sum(gaps[k] <= 100 * tol for k in plain),
                plain=len(plain),
                chance_pct=100 * chance(plain, tol),
                chance_with_finance_pct=100 * chance(everyone, tol),
            )
        )
save(pd.DataFrame(rows), "chance_matches.csv")
print(pd.DataFrame(rows).round(1).to_string())

at_least_3 = lambda share: sum(math.comb(7, j) * share**j * (1 - share) ** (7 - j) for j in range(3, 8))
print(
    "chance of 3 or more of 7 outside if the true share is 1/5 and 1/3:", round(at_least_3(1 / 5), 3), round(at_least_3(1 / 3), 3)
)
