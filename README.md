# Yemen Humanitarian Needs Triage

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

## Licence and citation
MIT. See `CITATION.cff`.
