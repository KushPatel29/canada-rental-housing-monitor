"""Small stand-ins for the StatCan and Bank of Canada downloads, in the publishers' formats.

The values are invented and only exercise the code: tests use them to prove the contracts
accept the right shape and stop on the wrong one. They never reach data/silver or data/gold.
"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "pipeline"))
from sources import BOC_SERIES, STATCAN_TABLES, TARGET_CMAS  # noqa: E402

TITLES = {
    "34100133": "Canada Mortgage and Housing Corporation, average rents for areas with a population of 10,000 and over",
    "34100127": "Canada Mortgage and Housing Corporation, vacancy rates, apartment structures of six units and over, privately initiated in census metropolitan areas",
    "34100154": "Canada Mortgage and Housing Corporation, housing starts, under construction and completions, census metropolitan areas, monthly",
    "17100148": "Population estimates, July 1, by census metropolitan area and census agglomeration, 2021 boundaries",
    "11100190": "Market income, government transfers, total income, income tax and after-tax income by economic family type",
    "18100205": "New housing price index, monthly",
}
STANDARD_TAIL = ["UOM", "UOM_ID", "SCALAR_FACTOR", "SCALAR_ID", "VECTOR", "COORDINATE",
                 "VALUE", "STATUS", "SYMBOL", "TERMINATED", "DECIMALS"]


def _rows(pid: str, rng: np.random.Generator) -> pd.DataFrame:
    annual = [str(y) for y in range(2013, 2026)]
    monthly = [f"{y}-{m:02d}" for y in range(2014, 2026) for m in range(1, 13)]
    out = []
    for code, name in TARGET_CMAS.items():
        base = {"535": 1.0, "933": 1.05, "537": 0.8, "532": 0.82}.get(code, 0.75)
        geo, dguid = f"{name}, Province", f"2021S0503{code}"
        if pid == "34100133":
            for s in ["Row and apartment structures of three units and over", "Row structures of three units and over"]:
                for ut, mult in [("Bachelor units", 0.7), ("One bedroom units", 0.85),
                                 ("Two bedroom units", 1.0), ("Three bedroom units", 1.2)]:
                    for i, y in enumerate(annual):
                        out.append({"REF_DATE": y, "GEO": geo, "DGUID": dguid, "Type of structure": s,
                                    "Type of unit": ut, "VALUE": round(1200 * base * mult * 1.04 ** i)})
        elif pid == "34100127":
            for y in annual:
                out.append({"REF_DATE": y, "GEO": geo, "DGUID": dguid,
                            "VALUE": round(float(rng.uniform(0.8, 4.5)), 1)})
        elif pid == "34100154":
            for est in ["Housing starts", "Housing under construction", "Housing completions"]:
                for t in ["Total units", "Single-detached units"]:
                    for mth in monthly:
                        out.append({"REF_DATE": mth, "GEO": geo, "DGUID": dguid, "Housing estimates": est,
                                    "Type of dwelling unit": t, "VALUE": int(rng.integers(100, 3000) * base)})
        elif pid == "17100148":
            for g in ["Total - gender", "Men+"]:
                for a in ["All ages", "0 to 4 years"]:
                    for i, y in enumerate(annual):
                        out.append({"REF_DATE": y, "GEO": geo, "DGUID": dguid, "Gender": g, "Age group": a,
                                    "VALUE": int(1_000_000 * base * 1.02 ** i)})
        elif pid == "11100190":
            for c in ["Median after-tax income", "Average after-tax income"]:
                for f in ["Economic families and persons not in an economic family", "Couple families"]:
                    for i, y in enumerate(annual):
                        out.append({"REF_DATE": y, "GEO": geo, "DGUID": dguid, "Income concept": c,
                                    "Economic family type": f, "VALUE": int(60000 * base * 1.03 ** i)})
        elif pid == "18100205":
            for k in ["Total (house and land)", "House only"]:
                for i, mth in enumerate(monthly):
                    out.append({"REF_DATE": mth, "GEO": geo, "DGUID": dguid, "New housing price indexes": k,
                                "VALUE": round(90 + i * 0.1, 1)})
    # a non-CMA row, which the pipeline must ignore
    out.append({**out[0], "GEO": "Canada", "DGUID": "2021A000011124"})
    df = pd.DataFrame(out)
    for col in STANDARD_TAIL:
        if col not in df:
            df[col] = "" if col != "STATUS" else ""
    dims = [c for c in df.columns if c not in ["REF_DATE", "GEO", "DGUID", *STANDARD_TAIL]]
    return df[["REF_DATE", "GEO", "DGUID", *dims, *STANDARD_TAIL]]


def write_statcan(raw: Path, pid: str, df: pd.DataFrame, title: str | None = None) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"{pid}.csv", "﻿" + df.to_csv(index=False))
        meta = f'"Cube Title","Product Id"\n"{title or TITLES[pid]}","{pid}"\n'
        zf.writestr(f"{pid}_MetaData.csv", meta)
    (raw / f"statcan_{pid}.zip").write_bytes(buf.getvalue())


def make(raw: Path, seed: int = 7) -> dict[str, pd.DataFrame]:
    raw.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    frames = {}
    for pid in sorted({t["pid"] for t in STATCAN_TABLES.values()}):
        frames[pid] = _rows(pid, rng)
        write_statcan(raw, pid, frames[pid])
    for spec in BOC_SERIES.values():
        dates = pd.date_range("2015-01-07", "2025-12-31", freq="7D")
        obs = [{"d": d.strftime("%Y-%m-%d"), spec["series"]: {"v": f"{3 + np.sin(i / 40):.2f}"}}
               for i, d in enumerate(dates)]
        (raw / f"boc_{spec['series']}.json").write_text(json.dumps({"observations": obs}))
    return frames


if __name__ == "__main__":
    make(Path(sys.argv[1]))
