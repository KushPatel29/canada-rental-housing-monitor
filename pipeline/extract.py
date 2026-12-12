"""Silver: turn the raw downloads into small, typed, tidy tables, held to contracts.

    python pipeline/extract.py                 # reads data/raw/, writes data/silver/*.csv

Every StatCan table is read the same way:

1. Check the metadata title says what we think the table is (a wrong table id stops the run).
2. Check every standard column is present.
3. Pick the members named in sources.py. A member that is not in the file stops the run and
   prints the members that are, so a renamed category is fixed on purpose.
4. Keep the target CMAs (by DGUID, not by name, because the tables spell names differently),
   from FIRST_YEAR on.
5. Check the values fall in a plausible range, and that every target CMA is present.

Suppressed cells (StatCan status "x", "F" or "..") are kept as empty values with their status,
never dropped, so a gap stays visible downstream.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sources import BOC_SERIES, CMA_ALIASES, FIRST_YEAR, STATCAN_TABLES, TARGET_CMAS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SILVER = ROOT / "data" / "silver"

STANDARD = ["REF_DATE", "GEO", "DGUID", "UOM", "UOM_ID", "SCALAR_FACTOR", "SCALAR_ID",
            "VECTOR", "COORDINATE", "VALUE", "STATUS", "SYMBOL", "TERMINATED", "DECIMALS"]
CMA_SCHEMA = "S0503"


class ContractError(Exception):
    """A source no longer looks the way the pipeline was written for."""


def read_statcan_zip(path: Path) -> tuple[pd.DataFrame, str]:
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        data_name = next(n for n in names if n.endswith(".csv") and "MetaData" not in n)
        meta_name = next((n for n in names if "MetaData" in n), None)
        df = pd.read_csv(zf.open(data_name), dtype=str, encoding="utf-8-sig", low_memory=False)
        title = ""
        if meta_name:
            meta_text = zf.read(meta_name).decode("utf-8-sig", errors="replace")
            first_rows = meta_text.splitlines()[:3]
            title = " ".join(first_rows)
    return df, title


def cma_code(dguid: pd.Series) -> pd.Series:
    """'2021S0503535' -> '535'; anything that is not a CMA -> NA."""
    dguid = dguid.fillna("")
    is_cma = dguid.str[4:9] == CMA_SCHEMA
    return dguid.str[9:].replace(CMA_ALIASES).where(is_cma)


def ref_period(ref: pd.Series, frequency: str) -> pd.Series:
    if frequency == "annual":
        return ref.str[:4].astype(int)
    return pd.to_datetime(ref.str[:7] + "-01").dt.date


def apply_contract(name: str, df: pd.DataFrame, title: str) -> pd.DataFrame:
    spec = STATCAN_TABLES[name]
    pid = spec["pid"]

    if not any(word in title.lower() for word in spec["title_has"]):
        raise ContractError(f"{name}: table {pid} title {title[:160]!r} does not mention "
                            f"{spec['title_has']}")

    missing = [c for c in ["REF_DATE", "GEO", "DGUID", "VALUE", "STATUS"] if c not in df.columns]
    if missing:
        raise ContractError(f"{name}: table {pid} lacks columns {missing}; has {list(df.columns)}")

    dims = [c for c in df.columns if c not in STANDARD]
    for dim, accepted in spec["filters"].items():
        if dim not in df.columns:
            raise ContractError(f"{name}: table {pid} has no dimension {dim!r}; dimensions are {dims}")
        present = set(df[dim].dropna().unique())
        chosen = next((m for m in accepted if m in present), None)
        if chosen is None:
            raise ContractError(f"{name}: none of {accepted} in {dim!r}; members are {sorted(present)}")
        df = df[df[dim] == chosen]

    unexpected = [d for d in dims if d not in spec["filters"] and d not in spec["keep_dims"]]
    for dim in unexpected:
        # A dimension we did not plan for must be a single member after filtering,
        # otherwise rows would be double-counted.
        if df[dim].nunique() > 1:
            raise ContractError(f"{name}: unplanned dimension {dim!r} has members "
                                f"{sorted(df[dim].unique())[:12]}")

    df = df.assign(cma_code=cma_code(df["DGUID"]))
    df = df[df["cma_code"].isin(TARGET_CMAS)]
    df = df.assign(period=ref_period(df["REF_DATE"], spec["frequency"]))
    year = df["period"] if spec["frequency"] == "annual" else pd.to_datetime(df["period"]).dt.year
    df = df[year >= FIRST_YEAR]

    absent = sorted(set(TARGET_CMAS) - set(df["cma_code"]))
    if absent:
        raise ContractError(f"{name}: CMAs missing from table {pid}: "
                            f"{[TARGET_CMAS[c] for c in absent]}")

    value = pd.to_numeric(df["VALUE"], errors="coerce")
    lo, hi = spec["value_range"]
    bad = df[(value < lo) | (value > hi)]
    if len(bad):
        raise ContractError(f"{name}: {len(bad)} values outside {spec['value_range']}, e.g. "
                            f"{bad[['GEO', 'REF_DATE', 'VALUE']].head(3).to_dict('records')}")

    out = pd.DataFrame({
        "cma_code": df["cma_code"],
        "geo_published": df["GEO"],
        "period": df["period"],
        **{d.lower().replace(" ", "_"): df[d] for d in spec["keep_dims"]},
        "value": value,
        "status": df["STATUS"].fillna(""),
    })
    keys = ["cma_code", "period", *[d.lower().replace(" ", "_") for d in spec["keep_dims"]]]
    dupes = out.duplicated(keys, keep=False)
    if dupes.any():
        raise ContractError(f"{name}: {dupes.sum()} duplicate rows on {keys}")
    return out.sort_values(keys).reset_index(drop=True)


def extract_boc(name: str, path: Path) -> pd.DataFrame:
    spec = BOC_SERIES[name]
    payload = json.loads(path.read_text())
    rows = [(o["d"], o.get(spec["series"], {}).get("v")) for o in payload["observations"]]
    df = pd.DataFrame(rows, columns=["date", "value"])
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna()
    lo, hi = spec["value_range"]
    if not df["value"].between(lo, hi).all():
        raise ContractError(f"{name}: values outside {spec['value_range']}")
    if df.empty:
        raise ContractError(f"{name}: no observations")
    return df


def profile(df: pd.DataFrame, title: str) -> str:
    """A compact description of a table, printed when its contract fails, to fix the contract fast."""
    dims = [c for c in df.columns if c not in STANDARD]
    lines = [f"    title: {title[:160]}", f"    REF_DATE: {df['REF_DATE'].min()} .. {df['REF_DATE'].max()}"]
    for d in dims:
        members = sorted(df[d].dropna().astype(str).unique())
        lines.append(f"    {d} ({len(members)}): {members[:30]}")
    codes = cma_code(df["DGUID"]).dropna().unique()
    lines.append(f"    target CMAs present: {sorted(set(codes) & set(TARGET_CMAS))}")
    return "\n".join(lines)


def main(raw: Path = RAW, silver: Path = SILVER) -> None:
    silver.mkdir(parents=True, exist_ok=True)
    cache: dict[str, tuple[pd.DataFrame, str]] = {}
    failures: list[str] = []
    for name, spec in STATCAN_TABLES.items():
        pid = spec["pid"]
        if pid not in cache:
            cache[pid] = read_statcan_zip(raw / f"statcan_{pid}.zip")
        df, title = cache[pid]
        try:
            out = apply_contract(name, df.copy(), title)
        except ContractError as err:
            failures.append(str(err))
            print(f"  FAILED {err}\n{profile(df, title)}")
            continue
        out.to_csv(silver / f"{name}.csv", index=False, lineterminator="\n")
        print(f"  silver/{name}.csv: {len(out):,} rows")
    for name, spec in BOC_SERIES.items():
        try:
            out = extract_boc(name, raw / f"boc_{spec['series']}.json")
        except ContractError as err:
            failures.append(str(err))
            print(f"  FAILED {err}")
            continue
        out.to_csv(silver / f"{name}.csv", index=False, lineterminator="\n")
        print(f"  silver/{name}.csv: {len(out):,} rows")
    if failures:
        raise ContractError(f"{len(failures)} contract(s) failed: " + " | ".join(failures))


if __name__ == "__main__":
    main()
