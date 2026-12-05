# Experiment protocol

## Unit of analysis
Area × humanitarian sector × observation date. Keep source, publication date, observation date, geography and uncertainty fields.

## Baselines
- B0: severity-only.
- B1: people-affected-only.
- B2: included transparent multi-factor score.
- B3: evidence agent with freshness/contradiction checks (future work).

## Metrics
- NDCG@k against expert-reviewed priority labels.
- Recall@k for critical needs.
- Source traceability coverage.
- Stale-evidence rate.
- Human override/correction rate.
- Harmful recommendation rate (target: zero).

## Split discipline
Split by geography and time, not random rows, to reduce leakage. Publish annotation protocol and adjudication notes. Do not report benchmark performance until a sufficiently large, independently reviewed dataset exists.
