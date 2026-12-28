"""Plain studies at common rates in 2024 US dollars, and what drives the spread between them.

Supplementary: not used in the note. Shares are Shapley shares of the variance of log cost; intervals resample countries.
Writes common_footing.csv, spread_shares.csv.
"""

import itertools
import math

import numpy as np
import pandas as pd

import model as M
from common import PLAIN, PLAIN_ALL, STUDIES, save
from rivals import usd2024

mid = {k: M.cases(STUDIES[k])[len(M.cases(STUDIES[k])) // 2] for k in PLAIN_ALL}
C = pd.DataFrame(
    [
        dict(
            key=k,
            main_sample=k in PLAIN,
            **{f"at_{int(100 * r)}pct": usd2024(k, M.lcoe(p, r)) for r in (0.03, 0.07, 0.10)},
            published_2024usd=usd2024(k, p["target"]),
        )
        for k, p in mid.items()
    ]
)
save(C, "common_footing.csv")

FACTORS = ["capital", "rate", "schedule", "operating", "output"]


def describe(k):
    p, z = mid[k], M.parts(mid[k])
    operating = usd2024(k, z["running"]) + usd2024(k, p["fom"]) / (M.HOURS * p["cf"])
    return dict(
        capital=usd2024(k, p["occ"]),
        rate=p["r"],
        schedule=(p["idc"], p.get("build"), p.get("profile"), p["life"]),
        operating=operating,
        running=usd2024(k, z["running"]),
        fom=usd2024(k, p["fom"]),
        output=p["cf"],
    )


X = {k: describe(k) for k in PLAIN_ALL}
base = dict(
    capital=np.median([v["capital"] for v in X.values()]),
    rate=0.10,
    schedule=("even", 5, None, 60),
    operating=np.median([v["operating"] for v in X.values()]),
    output=0.9,
)


def log_cost(v, on):
    pick = lambda f: v[f] if f in on else base[f]
    mode, build, profile, life = pick("schedule")
    r = pick("rate")
    return math.log(
        pick("capital") * M.idc(r, mode, build, profile) * M.crf(r, life) / (M.HOURS * pick("output")) + pick("operating")
    )


phi = np.array(
    [
        [
            sum(
                log_cost(v, set(o[: o.index(f) + 1])) - log_cost(v, set(o[: o.index(f)])) for o in itertools.permutations(FACTORS)
            )
            / 120
            for f in FACTORS
        ]
        for v in X.values()
    ]
)


def shares(index):
    z = phi[index]
    y = z.sum(1)
    return np.array([np.cov(z[:, j], y)[0, 1] for j in range(5)]) / np.var(y, ddof=1)


rows = []
for sample, keys in (("all plain studies", PLAIN_ALL), ("main sample", PLAIN)):
    rng, draws = np.random.default_rng(1), []
    where = {}
    for k in keys:
        where.setdefault(STUDIES[k]["country"], []).append(PLAIN_ALL.index(k))
    countries = sorted(where)
    for _ in range(4000):
        ix = [i for c in rng.choice(countries, len(countries)) for i in where[c]]
        if len(set(ix)) > 2:
            draws.append(shares(ix))
    low, high = np.percentile(draws, [5, 95], axis=0)
    for f, s, a, b in zip(FACTORS, shares([PLAIN_ALL.index(k) for k in keys]), low, high):
        rows.append(dict(sample=sample, input=f, share_pct=100 * s, low90=100 * a, high90=100 * b))
save(pd.DataFrame(rows), "spread_shares.csv")
