# Yemen Humanitarian Needs Triage

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25134617.svg)](https://doi.org/10.5281/zenodo.25134617)

**How can area- and sector-level humanitarian needs be ranked in a way that a coordinator can check line by line,
with every number traceable to its source and date?**

Version `0.1.0` (prototype) · Python 3.9+ · standard library only

This is a non-military, humanitarian decision-support prototype. It does not model conflict, identify targets,
infer positions or suggest routes through conflict areas. Every output is a recommendation for **human review**.

## What works in v0.1
- Reads a CSV of needs per area and sector: people affected, severity (1–5), access constraint (1–5), source and
  observation date.
- Validates each record and ranks the records with a transparent, deterministic score. The weights are visible in
  the code.
- Writes a coordination brief as JSON. The brief keeps each record's source and date, marks every item
  provisional and requires human review. Checking data freshness is planned for v0.2.
- 4 tests.

`data/sample_needs.csv` is a **synthetic** example with neutral area names. It contains no real figures.

## Next: real data (v0.2)
- Load the public Yemen datasets on OCHA's Humanitarian Data Exchange (HDX): people-in-need by district and cluster
  from the Humanitarian Needs Overview, and IOM DTM displacement figures. Keep their dataset ids, dates and licences
  in a manifest.
- Compare the transparent score against the official cluster priorities. Measure rank agreement, and record where
  and why they differ.
- Test sensitivity to the weights and to stale data.

## Run
```bash
pip install -e ".[dev]" && pytest -q
yemenrelief --input data/sample_needs.csv --output reports/priority_brief.json
```

## Real-data study: do two official measures of need rank Yemen's districts the same way?

`hapi_study/hapi_study.py` pulls Yemen tables from HDX HAPI (OCHA Centre for Humanitarian Data); the raw tables stay
local and are not committed. `hapi_study/offline_analysis.py` compares, for 329 districts, the 2025
Humanitarian Needs Overview count of people in need (intersectoral, JIAF) with the people in IPC food-insecurity
phase 3 or worse in the IPC current analysis of May-August 2025. Shares use each district's HNO 2025 population.

| Comparison | Spearman rank correlation | Top-20 districts in common |
|---|---|---|
| Counts of people | 0.98 | 18 of 20 |
| Share of the district's population | 0.49 | 6 of 20 |

Districts the two measures rank furthest apart (share of population, rank among 329):

| District | People in need | Rank | IPC 3+ | Rank |
|---|---|---|---|---|
| Al Masilah (Al Maharah) | 60% | 40 | 35% | 316 |
| Wadrah (Hajjah) | 42% | 255 | 60% | 3 |
| Al Wazi'yah (Ta'iz) | 64% | 30 | 40% | 270 |
| As Sudah (Amran) | 42% | 254 | 60% | 18 |
| Dhubab (Ta'iz) | 61% | 31 | 45% | 266 |
| Shu'ub (Sana'a City) | 60% | 70 | 40% | 298 |

![Needs against IPC](hapi_study/results/needs_vs_ipc.png)

Findings:

1. **By headcount the two measures agree almost perfectly**, but mostly because both grow with district
   population: big districts top both lists.
2. **By share of the population they agree only moderately** (Spearman 0.49), and only 6 of the 20 districts
   with the highest IPC 3+ share are also in the top 20 by people-in-need share. A coordinator who ranks by one
   measure would send aid to a different set of districts than one who ranks by the other.
3. **Some districts flip from near the top to near the bottom**, for example Wadrah (Hajjah), 3rd by IPC share and
   255th by people-in-need share. Each such gap is a question for the analysts, not proof that either figure is wrong.
4. For a triage tool, the measure and the unit (count or share) must be stated next to every ranking, because they
   change the answer.

Limits: one year; IPC shares are published in 5% steps (only 8 distinct values), which coarsens the share
ranking; the HNO people-in-need figure partly draws on food-security analysis, so the two are not independent.
Kaggle CPU notebook: `notebooks/yemen_hapi_cpu.ipynb`.

## Licence and citation
MIT. See `CITATION.cff`.
