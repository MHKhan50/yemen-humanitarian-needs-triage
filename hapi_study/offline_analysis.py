"""Offline analysis of the saved HDX HAPI tables (raw_needs.csv, raw_ipc.csv) for Yemen, at district (admin2) level.

Compared: HNO 2025 intersectoral people in need with the IPC current analysis of May-Aug 2025 (the same year, both
covering almost every district). Shares use the HNO 2025 total population of each district as denominator. Earlier
years are not compared: the matching IPC analyses cover only part of the country, and the HNO population table is
published for 2025 only.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

R = sys.argv[1] if len(sys.argv) > 1 else "hapi_study/results"
n = pd.read_csv(os.path.join(R, "raw_needs.csv"), low_memory=False)
i = pd.read_csv(os.path.join(R, "raw_ipc.csv"), low_memory=False)
n2 = n[(n.admin_level == 2) & (n.sector_code == "Intersectoral") & (n.category == "total")]
pop = n2[(n2.population_status == "all") & n2.reference_period_start.str.startswith("2025")].groupby("admin2_code").population.sum()
names = n2.groupby("admin2_code").admin2_name.first()
gov = n2.groupby("admin2_code").admin1_name.first()


def pin(year):
    d = n2[(n2.population_status == "INN") & n2.reference_period_start.str.startswith(year)]
    return d.groupby("admin2_code").population.sum()


def ipc3(start):
    d = i[(i.admin_level == 2) & (i.ipc_type == "current") & i.reference_period_start.str.startswith(start) & (i.ipc_phase == "3+")]
    return d.groupby("admin2_code").population_in_phase.sum()


def compare(p, q, label, top=20):
    df = pd.DataFrame({"name": names, "governorate": gov, "pin": p, "ipc3": q, "population": pop}).dropna(subset=["pin", "ipc3", "population"])
    df = df[df.population > 0]
    df["pin_share"] = df.pin / df.population
    df["ipc_share"] = (df.ipc3 / df.population).clip(upper=1.5)
    out = {"pair": label, "districts": int(len(df))}
    for a, b, k in (("pin", "ipc3", "counts"), ("pin_share", "ipc_share", "shares")):
        rho = spearmanr(df[a], df[b]).correlation
        ta, tb = set(df[a].nlargest(top).index), set(df[b].nlargest(top).index)
        out[k] = {"spearman": round(float(rho), 3), "top20_overlap": len(ta & tb)}
    df["rank_pin_share"] = df.pin_share.rank(ascending=False)
    df["rank_ipc_share"] = df.ipc_share.rank(ascending=False)
    df["rank_gap"] = df.rank_pin_share - df.rank_ipc_share
    out["pin_share_median"] = round(float(df.pin_share.median()), 3)
    out["ipc_share_median"] = round(float(df.ipc_share.median()), 3)
    top_ipc = df.nlargest(top, "ipc_share")
    out["top20_ipc_share_districts_outside_top_100_by_pin_share"] = int((top_ipc.rank_pin_share > 100).sum())
    out["largest_gaps"] = df.reindex(df.rank_gap.abs().sort_values(ascending=False).index).head(8)[
        ["name", "governorate", "pin_share", "ipc_share", "rank_pin_share", "rank_ipc_share"]].round(3).to_dict("records")
    return out, df


res = {}
o1, d1 = compare(pin("2025"), ipc3("2025-05"), "HNO 2025 vs IPC current May-Aug 2025")
res["2025"] = o1
res["ipc_share_distinct_values"] = int(d1.ipc_share.round(3).nunique())
d1.to_csv(os.path.join(R, "districts_2025.csv"))
json.dump(res, open(os.path.join(R, "summary.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.8))
ax[0].scatter(d1.pin_share, d1.ipc_share, s=14, color="#1f5fbf", alpha=0.7)
ax[0].plot([0, 1.2], [0, 1.2], color="#9e9e9e", lw=1)
ax[0].set_xlabel("People in need (HNO 2025), share of district population")
ax[0].set_ylabel("IPC phase 3+ (May-Aug 2025), share")
ax[0].set_title(f"{o1['districts']} districts, Spearman {o1['shares']['spearman']:.2f}")
r = d1.sort_values("rank_ipc_share")
ax[1].scatter(r.rank_ipc_share, r.rank_pin_share, s=12, color="#d62728", alpha=0.6)
ax[1].axvspan(0, 20, color="#f2c12e", alpha=0.25, label="Top 20 by IPC share")
ax[1].set_xlabel("Rank by IPC 3+ share"); ax[1].set_ylabel("Rank by people-in-need share")
ax[1].set_title("Same district, two rankings"); ax[1].legend(frameon=False, fontsize=8)
for a in ax:
    a.spines[["top", "right"]].set_visible(False); a.grid(alpha=0.3)
fig.tight_layout(); fig.savefig(os.path.join(R, "needs_vs_ipc.png"), dpi=160)
