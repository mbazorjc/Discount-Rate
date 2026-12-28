# What does a printed discount rate mean? Data and code

Inputs, scripts, and results for the technical note *What does a printed discount rate mean? Checking levelized costs in nuclear studies for developing countries*.

The scripts rebuild the published levelized costs of 16 nuclear cost studies from the inputs that the studies print. They solve each for the discount rate that its published cost implies, and compare that rate with the one it prints. The note's main sample is the 11 journal and conference papers. The other five (theses, preprints, self-deposited papers) are a check.

## Run it

Python 3.10 or later.

```
pip install -r requirements.txt
cd code
python run_all.py
```

It takes about ten seconds, needs no network, and writes every table to `results/`. The scripts also run if all files sit in one folder.

The code that draws the figures is available from the corresponding author on request: Jeremiah Chinonso Mbazor (jeresuccess-at-gmail-dot-com).

## What is here

| Folder | File | Holds |
|---|---|---|
| `data/` | `studies.csv` | The 75 studies considered at the last stage: 19 in, 18 out, 38 `UNREAD` (full text not opened). Column `found_by` marks the seven that came from citations or earlier searches rather than the search log |
| | `study_inputs.csv` | 320 entries: 222 printed values, each with its place in the source, and 98 inputs that the study does not state |
| | `published_costs.csv` | The published cost and rate that each study is tested against, fixed before the calculation |
| | `search_log.csv` | The 431 records screened, each with its decision |
| | `vendor_terms.csv` | Loan terms of vendor countries, each with its source and what was assumed |
| `code/` | `inputs.py` | Inputs as used, with the reason for each reading |
| | `inputs_initial.py` | Inputs at the first run, before four readings were corrected |
| | `rivals.py` | Rival plants, price index, price years |
| | `model.py` | The cost formula, interest during construction, implied rate |
| | `common.py` | Paths, study lists, shared tables |
| | `01_rebuild_costs.py` to `08_validation.py` | The analysis, in order |
| | `test_model.py` | Tests against hand calculations and explicit cash flows |
| `results/` | 32 CSV files | Written by the scripts |

## Which result comes from where

| In the note | File in `results/` | Script |
|---|---|---|
| Table 1: published costs only. Its inputs are in `code/inputs.py`. Table 3 and Figs. 2 and 4 | `rebuilt_costs.csv`, `implied_rates.csv`, `reproduction_grades.csv` | 01 |
| Fig. 1 | `studies.csv` and `search_log.csv` in `data/` | - |
| First run | `rebuilt_costs_initial.csv` | 01 |
| The 53 other printed costs, last column but one of Table 3 | `other_printed_costs.csv` (62 rows; nine belong to two studies outside the main sample) | 02 |
| Four figure cells of Vietnam 2026 that disagree with its own text | `vietnam_conflicting_cells.csv` | 02 |
| The expectation, in the main sample and in all 16 studies | `expectation.csv`, `expectation_all_studies.csv` | 03 |
| Matches by chance | `chance_matches.csv` | 03 |
| Table 2, Fig. 3, and the finance models | `finance_tests.csv`, `india_terms.csv`, `finance_real_nominal.csv`, `bangladesh2020_at_10pct.csv`, `finance_readings.csv`, `rebuilt_over_published.csv` | 03, 04 |
| Turning points, Fig. 5 | `turning_points.csv` | 05 |
| Turning points with inputs varied at random | `turning_points_spread.csv` | 05 |
| Vendor loans, Fig. 6 | `vendor_finance.csv`, `vendor_finance_checks.csv` | 07 |
| Bangladesh 2020 with its loan repaid on schedule | `bangladesh2020_loan_schedule.csv` | 07 |
| Supplementary Material: equations, 5% line, turning points, decisions after results, Bangladesh 2026, vendor loans | the `validation_*.csv` files | 08 |
| Not in the note | `rival_distance.csv`, `common_footing.csv`, `spread_shares.csv` | 05, 06 |

## Read before use

- **The expectation set in advance failed in part.** Fewer than a third of the plain studies were expected to lie more than a point from their printed rate. In the main sample, three of seven do.
- **Changes after results were known.** Four readings were corrected (`CORRECTED` in `inputs.py`), the main sample was limited to journal and conference papers, and the tests in `04_finance_models.py` were designed. Both runs are included.
- **The vendor-loan calculation is illustrative** and was added after the other results. It puts published loan terms on one reactor and leaves out fees, insurance, tax, and exchange rates, so costs with a loan are on the low side.
- "Not reconciled" means not reconciled from what is published. It is not a finding that a study is wrong.
- `data/study_inputs.csv` holds the values as first recorded. Where a later reading differs, `inputs.py` gives the value used and why.
- One record in `search_log.csv` (n = 382) is counted but listed without its title. It fails the public-grid rule.
- `reproduction_grades.csv` takes the worst end where an input is a range, and `implied_rates.csv` the median, so Colombia 2025 has a gap of 83.1% in one and 81.9% in the other.
- Some studies print one figure in two ways. Bangladesh 2020, for example, has 43.7 in one table and 43.8 in its abstract. `published_costs.csv` gives the value tested.
- The papers were searched for and read, and the code written and run, with AI tools (Claude, Anthropic).
- No text or figures of the studies are copied here beyond short factual entries. The studies' own licenses apply to the studies.

## License and citation

Code: MIT (`LICENSE`). Data and results: CC BY 4.0 (`LICENSE-DATA`). To cite, see `CITATION.cff`.
