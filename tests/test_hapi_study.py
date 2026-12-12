import os
import sys

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hapi_study"))
import hapi_study as hs  # noqa: E402


def test_analyse(tmp_path):
    areas = [f"YE{i:04d}" for i in range(30)]
    needs = pd.DataFrame({"admin2_code": areas, "admin2_name": areas, "population_status": "INN",
                          "sector_code": "Intersectoral", "category": "", "population": range(1000, 31000, 1000),
                          "reference_period_start": "2024-01-01"})
    ipc = pd.DataFrame({"admin2_code": areas, "admin2_name": areas, "ipc_phase": "3+", "ipc_type": "current",
                        "population_in_phase": [x * 0.5 for x in range(1000, 31000, 1000)],
                        "reference_period_start": "2024-01-01"})
    pop = pd.DataFrame({"admin2_code": areas, "admin2_name": areas, "population": [100000] * 30,
                        "reference_period_start": "2024-01-01"})
    res = hs.analyse({"needs": needs, "ipc": ipc, "population": pop}, str(tmp_path))
    assert res["areas"] == 30 and res["counts"]["spearman"] > 0.99
    hs.figure(str(tmp_path), str(tmp_path / "f.png"))
