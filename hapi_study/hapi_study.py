"""Do two official measures of need rank Yemen's districts the same way?

Data: HDX HAPI (OCHA Centre for Humanitarian Data), Yemen: (1) people in need from the Humanitarian Needs Overview
(JIAF, intersectoral), (2) people in IPC food-insecurity phase 3 or worse, (3) baseline population. All at the most
detailed shared admin level. The raw tables are saved first, so the analysis can be redone offline.

Questions: how well do the two measures agree on which areas are worst off (rank correlation, overlap of the top 20
areas), as counts and as shares of population; and which areas a coordinator would rank very differently.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

BASE = "https://hapi.humdata.org/api/v2/"
APP = base64.b64encode(b"masmatix-research:muzammal@masmatixinnovations.co.uk").decode()
ENDPOINTS = {
    "needs": ["affected-people/humanitarian-needs"],
    "ipc": ["food-security-nutrition-poverty/food-security", "food/food-security"],
    "population": ["geography-infrastructure/baseline-population", "population-social/population"],
}


def fetch(path: str, loc: str = "YEM", limit: int = 10000) -> pd.DataFrame:
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"location_code": loc, "output_format": "json", "limit": limit, "offset": offset,
                                    "app_identifier": APP})
        with urllib.request.urlopen(BASE + path + "?" + q, timeout=180) as r:
            data = json.loads(r.read()).get("data", [])
        rows += data
        if len(data) < limit:
            break
        offset += limit
    return pd.DataFrame(rows)


def get_all(out: str) -> dict:
    os.makedirs(out, exist_ok=True)
    got = {}
    for k, paths in ENDPOINTS.items():
        for p in paths:
            try:
                df = fetch(p)
                if len(df):
                    df.to_csv(os.path.join(out, f"raw_{k}.csv"), index=False)
                    print(k, p, df.shape, list(df.columns), flush=True)
                    got[k] = df
                    break
            except Exception as e:  # noqa: BLE001
                print("failed", k, p, e, flush=True)
    return got


def _latest(df: pd.DataFrame) -> pd.DataFrame:
    col = next((c for c in ("reference_period_start", "reference_period_end") if c in df), None)
    if col is None:
        return df
    d = pd.to_datetime(df[col], errors="coerce")
    return df[d == d.max()]


def _area(df: pd.DataFrame):
    for lvl in ("admin2", "admin1"):
        c = f"{lvl}_code"
        if c in df and df[c].notna().sum() > 0 and (df[c].astype(str).str.len() > 0).any():
            return c, f"{lvl}_name"
    return None, None


def needs_table(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    if "population_status" in d:
        d = d[d.population_status.astype(str).str.upper().isin(["INN", "IN NEED", "IN_NEED"])]
    sec = next((c for c in ("sector_code", "sector_name") if c in d), None)
    if sec:
        m = d[sec].astype(str).str.lower().str.contains("intersect|^int$|all", regex=True)
        if m.any():
            d = d[m]
    if "category" in d:
        tot = d.category.isna() | d.category.astype(str).str.strip().str.lower().isin(["", "total", "all", "none"])
        if tot.any():
            d = d[tot]
    return _latest(d)


def ipc_table(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    if "ipc_type" in d:
        cur = d.ipc_type.astype(str).str.lower().str.contains("current")
        if cur.any():
            d = d[cur]
    if "ipc_phase" in d:
        ph = d.ipc_phase.astype(str).str.strip()
        d = d[ph.isin(["3+", "3plus"])] if ph.isin(["3+", "3plus"]).any() else d[pd.to_numeric(ph, errors="coerce") >= 3]
    return _latest(d)


def by_area(d: pd.DataFrame, value_cols=("population", "population_in_phase")) -> pd.Series:
    code, name = _area(d)
    v = next(c for c in value_cols if c in d)
    return d.groupby(code)[v].sum(min_count=1), d.groupby(code)[name].first(), code


def analyse(got: dict, out: str) -> dict:
    from scipy.stats import spearmanr
    n, names, lvl = by_area(needs_table(got["needs"]))
    i, _, _ = by_area(ipc_table(got["ipc"]))
    df = pd.DataFrame({"name": names, "people_in_need": n, "ipc3plus": i}).dropna(subset=["people_in_need", "ipc3plus"])
    if "population" in got:
        p, _, _ = by_area(_latest(got["population"]))
        df["population"] = p
        df["pin_share"] = df.people_in_need / df.population
        df["ipc_share"] = df.ipc3plus / df.population
    res = {"level": lvl, "areas": int(len(df))}
    for a, b, k in (("people_in_need", "ipc3plus", "counts"), ("pin_share", "ipc_share", "shares")):
        if a in df and df[a].notna().sum() > 5:
            sub = df[[a, b]].replace([np.inf, -np.inf], np.nan).dropna()
            rho = spearmanr(sub[a], sub[b]).correlation
            top = 20 if len(sub) >= 60 else max(3, len(sub) // 5)
            ta, tb = set(sub[a].nlargest(top).index), set(sub[b].nlargest(top).index)
            res[k] = {"spearman": float(rho), "top_n": top, "top_overlap": len(ta & tb)}
            df[f"rank_{a}"] = df[a].rank(ascending=False); df[f"rank_{b}"] = df[b].rank(ascending=False)
    if "pin_share" in df:
        df["rank_gap"] = (df.rank_pin_share - df.rank_ipc_share).abs()
        res["largest_rank_gaps"] = df.nlargest(10, "rank_gap")[["name", "pin_share", "ipc_share", "rank_gap"]].round(3).to_dict("records")
    df.to_csv(os.path.join(out, "areas.csv"))
    with open(os.path.join(out, "summary.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=str)
    print(json.dumps(res, indent=1, default=str), flush=True)
    return res


def figure(out: str, path: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    df = pd.read_csv(os.path.join(out, "areas.csv"))
    x, y = ("pin_share", "ipc_share") if "pin_share" in df else ("people_in_need", "ipc3plus")
    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.scatter(df[x], df[y], color="#1f5fbf", s=18, alpha=0.7)
    ax.set_xlabel("People in need (HNO), " + ("share of population" if x == "pin_share" else "count"))
    ax.set_ylabel("IPC phase 3+, " + ("share of population" if x == "pin_share" else "count"))
    ax.set_title("Yemen: two measures of need, one point per area")
    ax.spines[["top", "right"]].set_visible(False); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="hapi_study/results"); a = ap.parse_args()
    got = get_all(a.out)
    try:
        analyse(got, a.out); figure(a.out, os.path.join(a.out, "needs_vs_ipc.png"))
    except Exception as e:  # noqa: BLE001
        print("analysis failed; raw tables are saved for offline analysis:", repr(e), flush=True)


if __name__ == "__main__":
    main()
