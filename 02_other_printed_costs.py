"""Every other cost that a reproduced plain study prints for a changed input that it also prints.

used_to_choose = yes: the figure helped to choose how the study was read. Writes other_printed_costs.csv and vietnam_conflicting_cells.csv.
"""

import pandas as pd

import model as M
from common import STUDIES, save

base = {
    k: M.cases(STUDIES[k])[0] for k in ("uganda2022", "uzbekistan2026", "china2015", "mongolia2026", "vietnam2026", "mexico2004")
}
rows = []


def add(key, what, published, start=None, used="no", **change):
    p = {**(start or base[key]), **change}
    rows.append(dict(key=key, point=what, published=published, rebuilt=M.lcoe(p), used_to_choose=used))


small = base["uganda2022"]
large = {**small, "occ": 6034, "fom": 122.26, "om": 2.38}
for name, p, (cap, rate, life) in (("small", small, (83.28, 99.90, 79.96)), ("large", large, (87.85, 101.18, 81.67))):
    add("uganda2022", f"{name}, capital +20%", cap, p, occ=1.2 * p["occ"])
    add("uganda2022", f"{name}, rate 8%", rate, p, r=0.08)
    add("uganda2022", f"{name}, life 48", life, p, life=48)
add("uganda2022", "large, base", 79.77, large)

add("uzbekistan2026", "rate 4%", 65.9, r=0.04)

add("china2015", "rate +25%", 67.66, r=0.0925)
add("china2015", "rate -25%", 45.44, r=0.0555)
add("china2015", "availability -25%", 69.62, cf=0.6375)
add("china2015", "capital +25%", 66.21, used="yes", occ=4375)
add("china2015", "capital -25%", 45.77, used="yes", occ=2625)
add("china2015", "O&M +25%", 59.77, used="yes", om=15.1 * 1.25)
add("china2015", "O&M -25%", 52.22, used="yes", om=15.1 * 0.75)

add("mongolia2026", "rate 6%", 170, r=0.06)
add("mongolia2026", "rate 8.4%", 219, r=0.084)

REACTORS = {  # overnight cost, capacity factor, spending profile, cost at 5, 8 and 10% (ABWR at 8% is the main target)
    "ABWR": (1300, 0.87, (0.054, 0.205, 0.5962, 0.146), (22.66, None, 33.69)),
    "AP600": (1400, 0.80, (0.117, 0.453, 0.43), (23.9, 30.48, 35.21)),
    "EPR": (1241, 0.91, (0.054, 0.063, 0.454, 0.354, 0.076), (21.77, 27.59, 31.93)),
    "ACR": (1000, 0.85, (0.117, 0.453, 0.43), (20.06, 24.48, 27.66)),
}
for name, (occ, cf, profile, costs) in REACTORS.items():
    for r, cost in zip((0.05, 0.08, 0.10), costs):
        if cost:
            add(
                "mexico2004",
                f"{name}, {int(100 * r)}%",
                cost,
                used="yes" if r == 0.08 else "no",
                occ=occ,
                cf=cf,
                profile=profile,
                build=len(profile),
                r=r,
            )

# Vietnam 2026: its Figures 3 and 4a, Table 3 and Section 3.8. Where a cell of Figure 4a disagrees with the paper's own text
# or Figure 3, the text or Figure 3 is used here and the cell is listed in vietnam_conflicting_cells.csv.
VIETNAM = [
    ("rate 6%", 105.9, dict(r=0.06)),
    ("rate 12%", 210.9, dict(r=0.12)),
    ("5,000 per kW", 123.1, dict(occ=5000)),
    ("15,000 per kW", 311.9, dict(occ=15000)),
    ("6-year build", 156.6, dict(build=6)),
    ("12-year build", 202.9, dict(build=12)),
    ("availability 85%", 181.2, dict(cf=0.85)),
    ("availability 93%", 166.9, dict(cf=0.93)),
    ("fixed O&M 88", 167.5, dict(fom=88)),
    ("fixed O&M 132", 173.0, dict(fom=132)),
    ("variable O&M 2.64", 170.7, dict(om=2.64)),
    ("variable O&M 1.76", 169.8, dict(om=1.76)),
    ("fuel 11.51", 169.1, dict(fuel=11.51)),
    ("fuel 13.93", 171.5, dict(fuel=13.93)),
    ("uniform mid-year spending", 171.7, dict(idc="uniform_midyear")),
    ("all capital prepaid", 233.1, dict(idc="prepaid")),
    ("2040 inputs", 129.2, dict(occ=6000, build=6, cf=0.915, life=50, fom=105, om=2.15)),
    ("2050 inputs", 103.1, dict(occ=5000, build=4, cf=0.92, life=55, fom=102, om=2.1)),
    ("5,000 at 6%", 80.2, dict(r=0.06, occ=5000)),
    ("5,000 at 8%", 99.8, dict(r=0.08, occ=5000)),
    ("5,000 at 12%", 156.2, dict(r=0.12, occ=5000)),
    ("7,500 at 8%", 135.3, dict(r=0.08)),
    ("10,000 at 6%", 131.7, dict(r=0.06, occ=10000)),
    ("10,000 at 8%", 178.9, dict(r=0.08, occ=10000)),
    ("10,000 at 10%", 227.5, dict(occ=10000)),
    ("10,000 at 12%", 272.3, dict(r=0.12, occ=10000)),
    ("15,000 at 6%", 183.2, dict(r=0.06, occ=15000)),
    ("15,000 at 8%", 242.1, dict(r=0.08, occ=15000)),
    ("15,000 at 12%", 393.1, dict(r=0.12, occ=15000)),
    ("improved delivery", 127.0, dict(occ=6000, build=6, cf=0.93, fom=99, om=2.0)),
    ("upper-corner stress", 534.5, dict(occ=15000, r=0.12, build=12, cf=0.85, fom=132, om=2.64)),
    ("adder 500", 179.7, dict(occ=8000)),
    ("adder 1,000", 189.1, dict(occ=8500)),
    ("adder 2,000", 208.0, dict(occ=9500)),
]
for what, cost, change in VIETNAM:
    add("vietnam2026", what, cost, **change)
CELLS = [
    ("5,000 at 6%", 90.2, 80.2, dict(r=0.06, occ=5000)),
    ("7,500 at 6%", 115.9, 105.9, dict(r=0.06)),
    ("7,500 at 12%", 216.5, 210.9, dict(r=0.12)),
    ("15,000 at 10%", 301.9, 311.9, dict(occ=15000)),
]
save(
    pd.DataFrame(
        [
            dict(cell=w, figure_4a=x, elsewhere_in_the_paper=y, rebuilt=M.lcoe({**base["vietnam2026"], **c}))
            for w, x, y, c in CELLS
        ]
    ),
    "vietnam_conflicting_cells.csv",
)

T = pd.DataFrame(rows)
T["gap_pct"] = 100 * (T.rebuilt / T.published - 1)
save(T, "other_printed_costs.csv")
main = T[T.key.isin(["uganda2022", "uzbekistan2026", "mexico2004", "vietnam2026"])]
print(
    f"four reproduced studies of the main sample: {int((main.gap_pct.abs() <= 5).sum())} of {len(main)} within 5%, "
    f"largest gap {main.gap_pct.abs().max():.2f}%, not used to choose a reading: {int((main.used_to_choose == 'no').sum())}"
)
print(T[T.gap_pct.abs() > 3].to_string())
print(T.groupby("key").gap_pct.agg(["count", lambda x: x.abs().max()]))
