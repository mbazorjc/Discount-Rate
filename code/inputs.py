"""Inputs of the 16 testable studies, as used in the reported results.
Money is in the currency and price year of each study.
occ, decom: per kW (overnight cost, decommissioning). fom: per kW-year. om, fuel, other: per MWh.
build, life: years; a pair gives the low and high end where the study does not state one value.
r, cf: fractions. idc: how interest during construction enters
('even' = even spending, valued at start-up; 'none' = not in the study's formula; others = the study's own method).
basis: how the study labels its rate. target: the levelized cost that the study publishes, per MWh.
'why' records each reading decision. Where every value stands in its source: ../data/study_inputs.csv, same key."""


def c(name, target, r, **k):
    """One published cost and the inputs that belong to it alone."""
    return dict(case=name, target=target, r=r, **k)


STUDIES = {}
# ---------------- plain studies, testable
STUDIES["china2015"] = dict(
    cls="plain",
    country="China",
    basis="nominal, no inflation stated",
    price_year=2015,
    idc="even",
    build=5,
    life=60,
    cf=0.85,
    occ=3500,
    fom=0,
    om=15.1,
    fuel=0.0,
    cases=[c("AP1000", 55.99, 0.074)],
    why="CORRECTED after the first run: fuel left out. A change of 25% in the fuel price leaves the printed cost at 55.99, and its capital and O&M steps (10.22 and 3.77 for 25%) already add up to 56.0, so the published cost has no fuel in it. Decommissioning left out: the study says so. Construction interest in: its Figure 15 applies it",
)
STUDIES["colombia2025"] = dict(
    cls="plain",
    country="Colombia",
    basis="not stated",
    price_year=None,
    idc="even",
    build=55 / 12,
    life=(40, 60),
    cf=0.93,
    occ=0.7 * 8000 + 0.3 * 4000,
    fom=136,
    om=2.6,
    fuel=11.0,
    cases=[c("base, median", 77.71, 0.104)],
    why="2038 overnight cost by the study's rule: 70% of the 2024 value plus 30% of the 2050 value, moderate cases. Central values of the ranges. Its formula discounts spending year by year, so construction interest is in. Life not stated: 40 to 60 years",
)
STUDIES["colombia2025b"] = dict(
    cls="plain",
    country="Colombia",
    basis="real",
    price_year=2024,
    idc="none",
    build=None,
    life=40,
    cf=0.9275,
    occ=3139.93e3 / 206.805,
    fom=(129.43 + 80.97) * 1e3 / 206.805,
    om=0,
    fuel=0,
    cases=[c("real, deterministic", 232.15, 0.0475)],
    why="Formula puts all capital in year 0. Fuel: the study prints two estimates, 78.06 and 83.88 million a year, and doesn't say which it used; the mean is taken and both are shown. Decommissioning is not in its formula",
)
STUDIES["indonesia2021"] = dict(
    cls="plain",
    country="Indonesia",
    basis="not stated",
    price_year=2015,
    idc="even",
    build=6,
    life=60,
    cf=0.90,
    fom=0,
    fuel=4.67,
    cases=[
        c("China", 36.0, 0.10, occ=1.2 * 1087, om=2.74),
        c("Korea", 58.0, 0.10, occ=1.2 * 2021, om=9.65),
        c("Japan", 116.0, 0.10, occ=1.2 * 3883, om=6.5),
    ],
    other=1.0,
    why="Decommissioning, 1.0 per MWh, is in its formula. Waste, 1.0 per MWh, has a table row but no term: left out. CORRECTED after the first run: 20% contingency added, because the capital shares it prints (64, 72 and 70% of cost) only follow with contingency and construction interest both in (within 3%). No deduction for 5% own use. Formula discounts yearly spending, so construction interest is in",
)
STUDIES["indonesia2023"] = dict(
    cls="plain",
    country="Indonesia",
    basis="not stated",
    price_year=2030,
    idc="even",
    life=40,
    fom=0,
    om=0,
    other=1.0,
    cases=[
        c(f"{n} {int(r*100)}%", t, r, occ=o, build=b, cf=f, fuel=m)
        for n, o, b, f, m, ts in (
            ("CAREM-25", 8203.56, 4, 0.85, 32.13, (128.1, 153.1, 194.1)),
            ("KLT-40S", 9001.13, 4, 0.85, 24.38, (124.2, 150.7, 194.0)),
            ("HTR-PM", 3418.15, 5, 0.90, 47.63, (87.8, 97.2, 112.8)),
        )
        for r, t in zip((0.05, 0.07, 0.10), ts)
    ],
    why="2030 values, the year of its results. O&M and fuel is one figure, printed per kW but usable only per kWh. CAREM-25 uses Table 5's 32.13, which follows from its 2009 value at 4% inflation. Waste fee 1.0 is in its Figure 8. Decommissioning and liability: values applied are not stated, so left out. CAREM 100 and VBER-300: no inputs of their own found",
)
STUDIES["mexico2004"] = dict(
    cls="plain",
    country="Mexico",
    basis="not stated",
    price_year=None,
    idc="profile_applied",
    profile=(0.054, 0.205, 0.5962, 0.146),
    build=4,
    life=40,
    cf=0.87,
    occ=1300,
    fom=0,
    om=8.19,
    fuel=2.94,
    cases=[c("ABWR 8%", 28.98, 0.08)],
    why="CORRECTED after the first run. Its formula divides the annuity by (1+r), but the investment parts it prints for four reactors only follow without that division (within 0.6%; with it, 8% off). What a paper shows itself applying governs",
)
STUDIES["mongolia2026"] = dict(
    cls="plain",
    country="Mongolia",
    basis="real",
    price_year=2026,
    idc="even",
    build=55 / 12,
    life=40,
    cf=0.85,
    occ=12320,
    fom=0,
    om=20.9 + 5.2 + 3.0,
    fuel=12.6,
    other=1.1,
    decom=1145,
    cases=[c("on budget", 232.0, 0.09)],
    why="Values of its Table 21, already in 2026 dollars. Decommissioning: middle of 860 to 1,430 per kW",
)
STUDIES["uganda2022"] = dict(
    cls="plain",
    country="Uganda",
    basis="not stated",
    price_year=2020,
    idc="none",
    build=None,
    life=60,
    cf=0.90,
    occ=6183,
    fom=95.48,
    om=3.02,
    fuel=7 * 10.455 / 3.412142,
    cases=[c("small reactor", 78.01, 0.05)],
    why="Its formula multiplies fuel cost by heat rate, so 7 is per MWh of heat, although labelled per MWh. No construction interest in its formula",
)
STUDIES["uzbekistan2026"] = dict(
    cls="plain",
    country="Uzbekistan",
    basis="real",
    price_year=2026,
    idc="even",
    build=7,
    life=60,
    cf=0.85,
    occ=4250,
    fom=184.73,
    om=9.28,
    fuel=0.32 * 3.6 / 0.39,
    cases=[c("VVER-1000", 114.7, 0.10)],
    why="Construction interest is in, profile not given: default. Table note says 2030 dollars; costs were reported in 2026, taken as the price year and flagged",
)
STUDIES["uzbekistan2026smr"] = dict(
    cls="plain",
    country="Uzbekistan",
    basis="real",
    price_year=2025,
    idc="even",
    build=5,
    life=40,
    cf=0.85,
    occ=9090,
    fom=150,
    om=0,
    fuel=11.0,
    decom=909,
    cases=[c("3%", 89.7, 0.03), c("7%", 140.7, 0.07), c("10%", 191.4, 0.10)],
    why="Its own formula: even spending, decommissioning at 10% of overnight cost, 40 years",
)
STUDIES["vietnam2026"] = dict(
    cls="plain",
    country="Vietnam",
    basis="real",
    price_year=2025,
    idc="scurve",
    build=8,
    life=45,
    cf=0.91,
    occ=7500,
    fom=110,
    om=2.2,
    fuel=12.66,
    cases=[c("small reactor 2030", 170.3, 0.10)],
    why="Its own S-curve formula",
)
# ---------------- finance models: equivalent capital charge rate only
STUDIES["bangladesh2020"] = dict(
    cls="finance",
    country="Bangladesh",
    basis="not stated",
    price_year=None,
    idc="even",
    build=6,
    life=60,
    occ=12650 / 2.4,
    fom=0,
    decom=1000 / 2.4,
    loan=0.04,
    cases=[
        c(f"case {i+1}", t, 0.10, cf=f, om=o, fuel=u)
        for i, (t, f, o, u) in enumerate(
            zip(
                (49.5, 47.5, 46.0, 43.7, 63.7, 61.6, 59.4, 57.5, 82.5),
                (0.75, 0.80, 0.85, 0.90, 0.75, 0.80, 0.85, 0.90, 0.50),
                (7.82,) * 4 + (14.5,) * 5,
                (4.5,) * 4 + (11.2,) * 5,
            )
        )
    ],
    why="12.65 billion dollars over 2,400 MW as printed. Decommissioning fund of 1 billion is in its formula",
)
STUDIES["bangladesh2022"] = dict(
    cls="finance",
    country="Bangladesh",
    basis="not stated; costs inflated at 6%",
    price_year=2010,
    idc="even",
    build=7,
    life=60,
    cf=0.85,
    occ=5271 + 187.5 / 2.4,
    fom=91.45 + 51.71,
    om=0.69,
    fuel=0.68 * 10.4,
    other=1.0,
    decom=527 / 2.4,
    loan=0.129,
    cases=[c("base", 93.6, 0.0926)],
    why="External cost and yearly incremental capital are terms of its formula. Loan payments, equity returns, tax and inflation are left out here on purpose: the plain formula is the yardstick",
)
STUDIES["bangladesh2026"] = dict(
    cls="finance",
    country="Bangladesh",
    basis="not stated",
    price_year=None,
    idc="even",
    build=8,
    life=60,
    cf=0.90,
    occ=5800,
    fom=0,
    om=8.1 + 1.1,
    fuel=6.0,
    other=0.4 + 0.8 + 1.0,
    decom=696,
    loan=0.04,
    cases=[c("deterministic", 73.33, 0.05)],
    why="Modes of its ranges. The study applies the capacity factor to a net output that it says already includes it; the plain formula applies it once",
)
STUDIES["cameroon2026"] = dict(
    cls="finance",
    country="Cameroon",
    basis="not stated",
    price_year=2015,
    idc="even",
    build=(4, 10),
    life=60,
    cf=0.90,
    occ=5027.96,
    fom=0,
    om=16.5757,
    fuel=8.37994,
    loan=None,
    cases=[c("base", 169.74, 0.15)],
    why="Euro. Build time not stated: 4 to 10 years",
)
STUDIES["india2018"] = dict(
    cls="finance",
    country="India",
    basis="not stated; costs inflated at 3%",
    price_year=2010,
    idc="even",
    build=5,
    life=60,
    cf=0.85,
    occ=3000 * 1.03**2,
    fom=0,
    om=8.5,
    fuel=6.5,
    decom=339.84,
    loan=0.08,
    cases=[c("light water, once through", 139.3, 0.1019)],
    why="CORRECTED after the first run: 3,000 is at 2008 prices and the text raises it at 3% a year to 2010. Insurance and spent-fuel disposal: not usable, one has no clear base and the other no value",
)
