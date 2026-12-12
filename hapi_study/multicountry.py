"""Does the Yemen finding hold elsewhere? HNO people in need vs IPC phase 3+ across countries, district by district.

For each country with both tables in HDX HAPI: the latest Humanitarian Needs Overview year with intersectoral people
in need (PIN) and total population at admin-2 level, and the IPC current analysis of the same year covering the most
of those districts. Compared as in the Yemen study: Spearman correlation and top-k overlap of counts and of shares of
district population (k = 10% of districts, at least 5; overlap expected by chance is k*k/n). Intervals for the share
correlation from 1,000 resamples of districts. Raw tables are saved first; data stay under the sources' terms and are
not committed.
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

import hapi_study as hs

COUNTRIES = ("YEM", "AFG", "SOM", "SDN", "SSD", "HTI", "SYR", "COD", "ETH", "NGA", "MLI", "BFA", "NER", "TCD", "CAF",
             "MOZ", "MMR", "CMR", "COL", "VEN", "LBN", "PSE", "UKR", "BDI", "KEN", "SLV", "GTM", "HND", "ZWE", "MWI")


def fetch_country(c: str, out: str):
    got = {}
    for k in ("needs", "ipc"):
        f = os.path.join(out, f"raw_{k}_{c}.csv.gz")
        if os.path.exists(f):
            got[k] = pd.read_csv(f, low_memory=False); continue
        for p in hs.ENDPOINTS[k]:
            try:
                df = hs.fetch(p, c)
                if len(df):
                    df.to_csv(f, index=False, compression="gzip"); got[k] = df; break
            except Exception as e:  # noqa: BLE001
                print("failed", c, k, p, e, flush=True)
    return got


def ipc3_by_district(i: pd.DataFrame, start: str) -> pd.Series:
    d = i[(i.admin_level == 2) & (i.ipc_type.astype(str) == "current") & (i.reference_period_start.astype(str) == start)]
    ph = d.ipc_phase.astype(str).str.strip()
    if (ph == "3+").any():
        d = d[ph == "3+"]
    else:
        d = d[ph.isin(["3", "4", "5"])]
    return d.groupby("admin2_code").population_in_phase.sum()


def compare_country(n: pd.DataFrame, i: pd.DataFrame, n_boot: int = 1000, seed: int = 0):
    for col in ("admin_level", "sector_code", "category", "population_status", "reference_period_start"):
        if col not in n:
            return None, "needs table lacks " + col
    n2 = n[(n.admin_level == 2) & (n.sector_code == "Intersectoral") & (n.category.astype(str) == "total")]
    years = sorted({str(x)[:4] for x in n2[n2.population_status == "INN"].reference_period_start}, reverse=True)
    if not years:
        return None, "no admin-2 intersectoral PIN"
    if not len(i) or "ipc_phase" not in i:
        return None, "no IPC table"
    for y in years:
        ny = n2[n2.reference_period_start.astype(str).str.startswith(y)]
        pin = ny[ny.population_status == "INN"].groupby("admin2_code").population.sum()
        pop = ny[ny.population_status == "all"].groupby("admin2_code").population.sum()
        starts = sorted({s for s in i[(i.admin_level == 2) & (i.ipc_type.astype(str) == "current")].reference_period_start.astype(str)
                         if s.startswith(y)})
        best = None
        for s in starts:
            q = ipc3_by_district(i, s); m = len(set(q.index) & set(pin.index))
            if best is None or m > best[1]:
                best = (s, m, q)
        if best and best[1] >= 15:
            break
    else:
        return None, "no IPC current admin-2 analysis in an HNO year with 15+ matching districts"
    s, _, q = best
    df = pd.DataFrame({"pin": pin, "ipc3": q, "population": pop}).dropna(subset=["pin", "ipc3"])
    df = df[(df.pin > 0) | (df.ipc3 > 0)]
    nd = len(df); k = max(5, int(round(0.1 * nd)))
    out = {"hno_year": y, "ipc_period_start": s, "districts": nd, "pin_districts": int(len(pin)), "k": k,
           "chance_overlap": round(k * k / nd, 2),
           "counts": {"spearman": float(spearmanr(df.pin, df.ipc3).correlation),
                      "topk_overlap": len(set(df.pin.nlargest(k).index) & set(df.ipc3.nlargest(k).index))}}
    sh = df[df.population > 0].copy()
    if len(sh) >= 15:
        sh["a"], sh["b"] = sh.pin / sh.population, (sh.ipc3 / sh.population).clip(upper=1.5)
        ks = max(5, int(round(0.1 * len(sh))))
        rng = np.random.default_rng(seed); A, B = sh.a.to_numpy(), sh.b.to_numpy()
        bs = [spearmanr(A[ix], B[ix]).correlation for ix in (rng.integers(0, len(A), len(A)) for _ in range(n_boot))]
        out["shares"] = {"districts": int(len(sh)), "k": ks, "chance_overlap": round(ks * ks / len(sh), 2),
                         "spearman": float(spearmanr(A, B).correlation),
                         "spearman_ci95": [float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))],
                         "topk_overlap": len(set(sh.a.nlargest(ks).index) & set(sh.b.nlargest(ks).index)),
                         "pin_share_median": float(sh.a.median()), "ipc_share_median": float(sh.b.median())}
    return out, None


def run(countries, out: str, n_boot: int = 1000) -> dict:
    os.makedirs(out, exist_ok=True); res = {"countries": {}, "skipped": {}}
    for c in countries:
        g = fetch_country(c, out)
        if "needs" not in g or "ipc" not in g:
            res["skipped"][c] = "missing " + ", ".join(k for k in ("needs", "ipc") if k not in g); continue
        try:
            r, why = compare_country(g["needs"], g["ipc"], n_boot)
        except Exception as e:  # noqa: BLE001
            r, why = None, "error: " + repr(e)
        if r:
            res["countries"][c] = r
            print(c, r["hno_year"], r["ipc_period_start"], r["districts"], round(r["counts"]["spearman"], 2),
                  round(r.get("shares", {}).get("spearman", float("nan")), 2), flush=True)
        else:
            res["skipped"][c] = why; print(c, "skipped:", why, flush=True)
    with open(os.path.join(out, "multicountry_summary.json"), "w") as fh:
        json.dump(res, fh, indent=1)
    return res


def figure(res: dict, path: str):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    C = {c: v for c, v in res["countries"].items() if "shares" in v}
    if not C:
        return
    cs = sorted(C, key=lambda c: C[c]["shares"]["spearman"]); x = np.arange(len(cs))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
    ax[0].bar(x - 0.2, [C[c]["counts"]["spearman"] for c in cs], 0.4, color="#1f5fbf", label="counts")
    sv = np.array([C[c]["shares"]["spearman"] for c in cs]); ci = np.array([C[c]["shares"]["spearman_ci95"] for c in cs])
    ax[0].bar(x + 0.2, sv, 0.4, color="#f2c12e", label="shares of population")
    ax[0].errorbar(x + 0.2, sv, yerr=np.clip(np.array([sv - ci[:, 0], ci[:, 1] - sv]), 0, None), fmt="none", ecolor="black", capsize=2, lw=0.8)
    ax[0].set_xticks(x, cs); ax[0].axhline(0, color="black", lw=0.8); ax[0].legend(frameon=False, fontsize=8)
    ax[0].set_title("Spearman correlation, HNO people in need vs IPC phase 3+, by district", fontsize=10)
    ov = [C[c]["shares"]["topk_overlap"] / C[c]["shares"]["k"] for c in cs]; ch = [C[c]["shares"]["chance_overlap"] / C[c]["shares"]["k"] for c in cs]
    ov_c = [C[c]["counts"]["topk_overlap"] / C[c]["k"] for c in cs]
    ax[1].bar(x - 0.2, ov_c, 0.4, color="#1f5fbf", label="counts"); ax[1].bar(x + 0.2, ov, 0.4, color="#f2c12e", label="shares")
    ax[1].scatter(x + 0.2, ch, color="#d62728", marker="_", s=200, zorder=3, label="expected by chance (shares)")
    ax[1].set_xticks(x, cs); ax[1].set_ylim(0, 1); ax[1].legend(frameon=False, fontsize=8)
    ax[1].set_title("Top 10% of districts named by both measures (share of k)", fontsize=10)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(path, dpi=160)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="hapi_study/results/multicountry")
    ap.add_argument("--countries", nargs="+", default=list(COUNTRIES)); ap.add_argument("--boot", type=int, default=1000)
    a = ap.parse_args()
    res = run(a.countries, a.out, a.boot); figure(res, os.path.join(a.out, "multicountry.png"))
    print(json.dumps(res["skipped"], indent=1))


if __name__ == "__main__":
    main()
