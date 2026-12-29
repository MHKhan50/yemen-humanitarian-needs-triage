# Yemen Humanitarian Needs Triage

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25136428.svg)](https://doi.org/10.5281/zenodo.25136428)
[![tests](https://github.com/MHKhan50/yemen-humanitarian-needs-triage/actions/workflows/tests.yml/badge.svg)](https://github.com/MHKhan50/yemen-humanitarian-needs-triage/actions/workflows/tests.yml)

**How can area- and sector-level humanitarian needs be ranked in a way that a coordinator can check line by line,
with every number traceable to its source and date?**

Version `0.1.0` (prototype) · Python 3.9+ · standard library only

This is a non-military, humanitarian decision-support prototype. It does not model conflict, identify targets,
infer positions or suggest routes through conflict areas. Every output is a recommendation for **human review**.

**Main finding (real data):** By headcount the two measures agree almost perfectly.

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

### Does it hold beyond Yemen? Eleven countries

`hapi_study/multicountry.py` repeats the comparison for every country in HDX HAPI with both tables at district
(admin-2) level: the latest HNO year with intersectoral people in need, against the IPC current analysis of the same
year covering the most of those districts. Of 30 countries tried, 11 have both (counts), and 7 also have district
populations for shares; the other 19 lack one of the tables at this level (reasons in the summary). Top-k overlap
uses the top 10% of districts (at least 5); 95% intervals from 1,000 resamples of districts. Kaggle notebook
`notebooks/hno_vs_ipc_multicountry_cpu.ipynb`; numbers in `hapi_study/results/multicountry/multicountry_summary.json`.

![Spearman correlation and top-10% overlap by country](hapi_study/results/multicountry/multicountry.png)

| Country | Districts | Spearman, counts | Spearman, shares (95% CI) | Top 10% in common, shares (chance) |
|---|---|---|---|---|
| Yemen | 329 | 0.98 | 0.49 (0.39-0.57) | 7 of 33 (3.3) |
| Central African Rep. | 50 | 0.96 | 0.41 (0.12-0.67) | 1 of 5 (0.5) |
| South Sudan | 77 | 0.82 | 0.60 (0.42-0.73) | 3 of 8 (0.8) |
| Sudan | 187 | 0.79 | **0.10** (-0.06-0.25) | 8 of 19 (1.9) |
| Chad | 66 | 0.51 | 0.27 (-0.01-0.51) | 3 of 7 (0.7) |
| Mali | 32 | 0.36 | 0.70 (0.45-0.83) | 2 of 5 (0.8) |
| Afghanistan | 28 | 0.10 | 0.12 (-0.25-0.44) | 0 of 5 (0.9) |
| Cameroon / Nigeria / Mozambique / Niger | 42 / 65 / 46 / 32 | 0.75 / 0.59 / 0.32 / 0.23 | no district population | |

Findings:

5. **The Yemen pattern is the common one.** In five of the seven countries with shares (Yemen, Central African
   Republic, South Sudan, Sudan, Chad), the two measures agree much more on how many people are in need than on
   where the need is most concentrated. Sudan is the starkest case: 0.79 on counts, 0.10 on shares, an interval that
   includes no agreement at all.
6. **Even headcounts do not always agree.** Outside Yemen and the Central African Republic the count correlation
   ranges from 0.82 down to 0.23 (Niger), leaving aside Afghanistan (below), so the "big districts top both lists" effect is not universal.
7. **Mali and Afghanistan are not comparable as they stand.** Mali's IPC phase 3+ share has a median of 4% against
   a people-in-need share of 49%, and in Afghanistan only 28 of 401 HNO districts match an IPC unit and the IPC
   population exceeds the HNO population in most of them. These look like differences in the units and populations
   the two analyses use, not like a finding about need; they are reported, not interpreted.

Limits of the multi-country check: one year per country (2025, Mozambique 2024); the district match is by admin-2
code, so countries whose IPC analysis uses other units (livelihood zones, groups of districts) drop out or match
poorly; shares need an HNO population table, which 4 of the 11 countries lack at district level.

## Prototype (v0.1)
- Reads a CSV of needs per area and sector: people affected, severity (1–5), access constraint (1–5), source and
  observation date.
- Validates each record and ranks the records with a transparent, deterministic score. The weights are visible in
  the code.
- Writes a coordination brief as JSON. The brief keeps each record's source and date, marks every item
  provisional and requires human review. Checking data freshness is planned for v0.2.
- 4 tests.

`data/sample_needs.csv` is a **synthetic** example with neutral area names. It contains no real figures.

## Run
```bash
pip install -e ".[dev]" && pytest -q
yemenrelief --input data/sample_needs.csv --output reports/priority_brief.json
```

## Limitations

- **Real-data study:** One year; IPC shares are published in 5% steps (only 8 distinct values), which coarsens the share ranking; the HNO people-in-need figure partly draws on food-security analysis, so the two are not independent.

## Roadmap

- Compare the transparent score against the official cluster priorities. Measure rank agreement, and record where
  and why they differ.
- Test sensitivity to the weights and to stale data.

## Licence and citation
MIT. See `CITATION.cff`.

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
