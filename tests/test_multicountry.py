import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hapi_study"))
import multicountry as mc  # noqa: E402


def _tables(n=40, seed=0):
    rng = np.random.default_rng(seed); need, ipc = [], []
    for d in range(n):
        pop = int(rng.integers(20000, 200000)); share = rng.uniform(0.2, 0.9)
        base = {"admin_level": 2, "admin2_code": f"D{d}", "sector_code": "Intersectoral", "category": "total",
                "reference_period_start": "2025-01-01T00:00:00"}
        need += [{**base, "population_status": "all", "population": pop}, {**base, "population_status": "INN", "population": int(pop * share)}]
        for ph, f in (("3+", share * rng.uniform(0.5, 1.0)), ("1", 0.2)):
            ipc.append({"admin_level": 2, "admin2_code": f"D{d}", "ipc_type": "current", "ipc_phase": ph,
                        "reference_period_start": "2025-05-01T00:00:00", "population_in_phase": int(pop * f)})
    return pd.DataFrame(need), pd.DataFrame(ipc)


def test_compare_country(tmp_path):
    n, i = _tables()
    r, why = mc.compare_country(n, i, n_boot=50)
    assert why is None and r["districts"] == 40 and r["hno_year"] == "2025"
    assert r["counts"]["spearman"] > 0.5
    lo, hi = r["shares"]["spearman_ci95"]
    assert lo <= r["shares"]["spearman"] <= hi
    mc.figure({"countries": {"AAA": r, "BBB": r}}, str(tmp_path / "f.png"))


def test_skip_without_pin():
    n, i = _tables()
    r, why = mc.compare_country(n[n.population_status == "all"], i)
    assert r is None and "PIN" in why
