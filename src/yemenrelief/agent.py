"""Humanitarian prioritisation agent. It ranks needs, never people or military targets."""
from dataclasses import dataclass, asdict
from typing import Iterable
import csv
from pathlib import Path

@dataclass(frozen=True)
class Need:
    area: str
    sector: str
    people_affected: int
    severity: int
    access_constraint: int
    source: str
    observed_on: str

def validate(n: Need):
    if not n.area.strip() or not n.sector.strip() or not n.source.strip():
        raise ValueError("area, sector and source are required")
    if n.people_affected < 0: raise ValueError("people_affected must be non-negative")
    if not 1 <= n.severity <= 5: raise ValueError("severity must be 1..5")
    if not 0 <= n.access_constraint <= 5: raise ValueError("access_constraint must be 0..5")

def score(n: Need) -> float:
    validate(n)
    # Transparent heuristic: severity and scale dominate; access constraint adds urgency.
    scale = min(n.people_affected / 10000, 10)
    return round(0.55 * n.severity + 0.35 * scale + 0.10 * n.access_constraint, 4)

def prioritise(needs: Iterable[Need]):
    rows = []
    for n in needs:
        rows.append({**asdict(n), "priority_score": score(n),
                     "priority_band": "critical" if score(n) >= 4.0 else "high" if score(n) >= 2.8 else "monitor"})
    return sorted(rows, key=lambda r: (-r["priority_score"], r["area"], r["sector"]))

def load_csv(path):
    result=[]
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            result.append(Need(row["area"], row["sector"], int(row["people_affected"]),
                               int(row["severity"]), int(row["access_constraint"]),
                               row["source"], row["observed_on"]))
    return result

def agent_brief(rows):
    """Produce a traceable action brief; recommendations require human validation."""
    if not rows: return {"summary":"No needs records supplied.", "recommendations":[], "limitations":["No input data."]}
    top=rows[:5]
    recs=[{"area":r["area"],"sector":r["sector"],
           "suggested_coordination":"Request field verification and coordinate with qualified humanitarian partners.",
           "evidence":r["source"],"observed_on":r["observed_on"],
           "confidence":"provisional","human_review_required":True} for r in top]
    return {"summary":f"{len(rows)} needs records ranked; {len(top)} surfaced for review.",
            "recommendations":recs,
            "limitations":["Scores are prioritisation aids, not verified needs assessments.",
                           "Do not infer safe routes, armed-group positions, or operational access.",
                           "Humanitarian partners must validate source freshness, feasibility and do-no-harm implications."]}
