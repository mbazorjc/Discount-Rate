"""Rival plants: printed costs and, where the study gives them, inputs. Same units as inputs.py."""

GJ_PER_MWH = 3.6
MMBTU_PER_MWH = 3.412142
GAS_PRICE = 4.44  # Uzbekistan 2026, US$ per GJ
GAS_EFFICIENCY = 0.61  # Uzbekistan 2026

# The rival that the study's conclusion names; if several, the cheapest that can run steadily or on demand, judged by its
# capacity factor; if none, the cheapest that burns fuel or runs at a high capacity factor.
RIVAL_COST = dict(
    china2015=("coal", 38.53),
    mexico2004=("gas, first price", 37.49),
    uganda2022=("geothermal", 43.33),
    uzbekistan2026=("gas, combined cycle", 54.5),
    uzbekistan2026smr=("gas, combined cycle", (61, 66, 70)),
    vietnam2026=("coal", 92.8),
    mongolia2026=("coal, capacity and fuel", 49.0),
    colombia2025b=("coal, fluidised bed", 99.45),
    colombia2025=("coal, middle of 60 to 120", 90.0),
    indonesia2021=("Java-Bali supply cost", 65.2),
    indonesia2023=("coal", 47.9),
    bangladesh2020=("gas, public plant", 31.3),
    bangladesh2022=("imported coal, 8.10 taka against 7.94", 93.6 * 8.1 / 7.94),
    bangladesh2026=("gas", 65.0),
    cameroon2026=("hydropower", 61.35),
    india2018=("coal tariff, 1.2 rupees at 65 a dollar", 1.2 / 65 * 1000),
)

RIVAL_INPUTS = dict(
    china2015=dict(occ=600, cf=0.90, life=35, build=3, idc="even", fom=11.03, om=2.76, fuel=11 / 0.45),
    mexico2004=dict(
        occ=500, cf=0.80, life=25, build=2, idc="profile_applied", profile=(0.738, 0.262), fom=0, om=3.26, fuel=27.55
    ),
    uganda2022=dict(occ=2772, cf=0.90, life=30, build=None, idc="none", fom=137.5, om=1.17, fuel=0),
    uzbekistan2026=dict(
        occ=1341, cf=0.92, life=32, build=3, idc="even", fom=31.41, om=3.19, fuel=GAS_PRICE * GJ_PER_MWH / GAS_EFFICIENCY
    ),
    uzbekistan2026smr=dict(occ=780, cf=0.70, life=25, build=3, idc="even", fom=20, om=3, fuel=7.22 * MMBTU_PER_MWH / 0.57),
)
UGANDA_HYDRO = dict(occ=2769, cf=0.54, life=80, build=None, idc="none", fom=42.01, om=1.4, fuel=0)

# US GDP deflator, 2017 = 100, Bureau of Economic Analysis through FRED (series A191RD3A086NBEA), opened 27 December 2026.
# The 2026 value was not published yet: 2025 is used in its place.
DEFLATOR = {
    2003: 77.006,
    2004: 79.077,
    2009: 88.556,
    2010: 89.632,
    2015: 97.316,
    2016: 98.241,
    2017: 100.0,
    2018: 102.291,
    2019: 103.979,
    2020: 105.377,
    2021: 110.186,
    2022: 118.023,
    2023: 122.390,
    2024: 125.428,
    2025: 128.986,
    2026: 128.986,
}
EURO_PER_DOLLAR_2015 = 0.901296423367095  # World Bank, PA.NUS.FCRF

# Price year: the study's own; where it gives none (ASSUMED), the year before publication.
PRICE_YEAR = dict(
    china2015=2015,
    colombia2025=2024,
    colombia2025b=2024,
    indonesia2021=2015,
    indonesia2023=2030,
    mexico2004=2003,
    mongolia2026=2026,
    uganda2022=2020,
    uzbekistan2026=2026,
    uzbekistan2026smr=2025,
    vietnam2026=2025,
    bangladesh2020=2019,
    bangladesh2022=2010,
    bangladesh2026=2025,
    cameroon2026=2015,
    india2018=2010,
)
ASSUMED = {"colombia2025", "mexico2004", "bangladesh2020", "bangladesh2026"}


def usd2024(key, x):
    """Study's own money to 2024 US dollars."""
    if key == "cameroon2026":
        x = x / EURO_PER_DOLLAR_2015
    if key == "indonesia2023":  # its 2030 values are 2009 values raised at 4% a year for 21 years
        return x / 1.04**21 * DEFLATOR[2024] / DEFLATOR[2009]
    return x * DEFLATOR[2024] / DEFLATOR[PRICE_YEAR[key]]
