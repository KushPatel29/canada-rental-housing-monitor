"""Generate a synthetic GTA multifamily portfolio, the kind of export a REIT's property
management system (Yardi, MRI) produces.

    python synthetic/generate_portfolio.py            # writes data/raw_synthetic/*.csv

THE OPERATOR IS FICTIONAL. "Lakeview Demo REIT" and its 12 buildings, tenants, rents and costs
are invented by this script with a fixed seed, so the operations half of the project can show
what a landlord's analyst does (rent roll, arrears, turnover, NOI, loss-to-lease) without any
real company's data. The market half of the project uses only real public data.

What is realistic on purpose:
* Ontario rent control. Units first occupied on or before 15 Nov 2018 can only be raised by
  the provincial guideline on each lease anniversary; newer units are exempt.
* Vacancy decontrol. On turnover a unit is re-let at the current market rent, so long tenancies
  build up "loss-to-lease" (in-place rent below market).
* A softer market from 2024: slower lease-up and lower new-lease rents (assumptions are in
  MARKET_GROWTH below and are not CMHC figures).
* Arrears. Most tenants pay on time; a few pay late; a very few stop paying for months.

What is deliberately broken, because real exports are (each defect is caught downstream):
* duplicated rent-roll rows, one property-month exported in cents, leases that end before they
  start, and unit types spelled four ways.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pipeline"))
from sources import ONTARIO_GUIDELINE  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw_synthetic"
SEED = 20261212
MONTHS = pd.period_range("2022-01", "2025-12", freq="M")

# Assumed growth in new-lease (market) rents for purpose-built rentals, by calendar year.
# Pre-2022 back-casting uses PRE_2022_GROWTH. These are the generator's assumptions, not data.
MARKET_GROWTH = {2022: 0.09, 2023: 0.07, 2024: 0.01, 2025: -0.03}
PRE_2022_GROWTH = 0.04
PRE_2018_GUIDELINE = 0.02  # flat assumption for back-casting in-place rents before 2018

# Market rent in January 2022 for a pre-2018 building, by CMA and unit type (dollars/month).
BASE_RENT = {
    "535": {"Bachelor": 1350, "1 Bedroom": 1625, "2 Bedroom": 1950, "3 Bedroom": 2300},
    "537": {"Bachelor": 1050, "1 Bedroom": 1275, "2 Bedroom": 1525, "3 Bedroom": 1800},
    "532": {"Bachelor": 1100, "1 Bedroom": 1325, "2 Bedroom": 1575, "3 Bedroom": 1850},
}
NEW_BUILD_PREMIUM = 1.22

PROPERTIES = [
    # id, name, municipality, cma_code, year_built, units, mix (bach, 1, 2, 3)
    ("P01", "Lakeview Towers", "Toronto", "535", 1968, 212, (0.15, 0.45, 0.35, 0.05)),
    ("P02", "Danforth Court", "Toronto", "535", 1972, 96, (0.10, 0.50, 0.35, 0.05)),
    ("P03", "Parkdale Gardens", "Toronto", "535", 1964, 140, (0.20, 0.50, 0.25, 0.05)),
    ("P04", "Liberty Lofts", "Toronto", "535", 2021, 180, (0.20, 0.50, 0.25, 0.05)),
    ("P05", "Erin Mills Place", "Mississauga", "535", 1985, 158, (0.05, 0.40, 0.45, 0.10)),
    ("P06", "Bramalea Commons", "Brampton", "535", 1979, 124, (0.05, 0.35, 0.45, 0.15)),
    ("P07", "Square One Residences", "Mississauga", "535", 2020, 210, (0.15, 0.45, 0.35, 0.05)),
    ("P08", "Stoney Creek Terrace", "Hamilton", "537", 1976, 110, (0.05, 0.45, 0.40, 0.10)),
    ("P09", "Westdale Manor", "Hamilton", "537", 1962, 64, (0.10, 0.55, 0.30, 0.05)),
    ("P10", "Harbour Lights", "Hamilton", "537", 2022, 120, (0.10, 0.50, 0.35, 0.05)),
    ("P11", "Simcoe Street Apartments", "Oshawa", "532", 1970, 88, (0.05, 0.45, 0.40, 0.10)),
    ("P12", "Taunton Ridge", "Oshawa", "532", 1990, 102, (0.05, 0.40, 0.45, 0.10)),
]
UNIT_TYPES = ["Bachelor", "1 Bedroom", "2 Bedroom", "3 Bedroom"]
SQFT = {"Bachelor": 420, "1 Bedroom": 620, "2 Bedroom": 850, "3 Bedroom": 1050}
# How the PMS spells unit types, by property: the staging layer maps these back.
SPELLINGS = {
    "A": {"Bachelor": "Bachelor", "1 Bedroom": "1 Bedroom", "2 Bedroom": "2 Bedroom", "3 Bedroom": "3 Bedroom"},
    "B": {"Bachelor": "BACH", "1 Bedroom": "1BR", "2 Bedroom": "2BR", "3 Bedroom": "3BR"},
    "C": {"Bachelor": "Studio", "1 Bedroom": "One Bedroom", "2 Bedroom": "Two Bedroom", "3 Bedroom": "Three Bedroom"},
}
SPELLING_BY_PROPERTY = {p[0]: "ABCABCABCABC"[i] for i, p in enumerate(PROPERTIES)}


def market_index(year: int, month: int) -> float:
    """Market rent level relative to January 2022 (=1.0), compounding monthly within a year."""
    t = year + (month - 1) / 12
    if t < 2022:
        return (1 + PRE_2022_GROWTH) ** (t - 2022)
    level = 1.0
    for y in range(2022, year):
        level *= 1 + MARKET_GROWTH[y]
    return level * (1 + MARKET_GROWTH[year]) ** ((month - 1) / 12)


def guideline(year: int) -> float:
    return ONTARIO_GUIDELINE.get(year, PRE_2018_GUIDELINE)


@dataclass
class Lease:
    lease_id: str
    unit_id: str
    tenant_id: str
    start: date
    rent: float
    end: date | None = None
    payer: str = "good"  # good | late | default


def round5(x: float) -> float:
    return float(round(x / 5) * 5)


def main(out: Path = OUT, seed: int = SEED) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    out.mkdir(parents=True, exist_ok=True)

    props, units = [], []
    for pid, name, muni, cma, built, n, mix in PROPERTIES:
        first_occupied = date(built, 6, 1) if built < 2020 else date(built, 9, 1)
        controlled = first_occupied <= date(2018, 11, 15)
        props.append(dict(property_id=pid, property_name=name, municipality=muni, cma_code=cma,
                          year_built=built, first_occupied=first_occupied, rent_controlled=controlled,
                          unit_count=n))
        types = rng.choice(UNIT_TYPES, size=n, p=mix)
        for i, ut in enumerate(sorted(types, key=UNIT_TYPES.index)):
            floor = 1 + i // 12
            units.append(dict(unit_id=f"{pid}-{floor:02d}{i % 12 + 1:02d}", property_id=pid,
                              unit_type=ut, sq_ft=int(SQFT[ut] * rng.uniform(0.9, 1.1))))
    props_df, units_df = pd.DataFrame(props), pd.DataFrame(units)
    prop = props_df.set_index("property_id")

    def market_rent(unit: dict, y: int, m: int) -> float:
        p = prop.loc[unit["property_id"]]
        base = BASE_RENT[p.cma_code][unit["unit_type"]]
        prem = NEW_BUILD_PREMIUM if not p.rent_controlled else 1.0
        return base * prem * market_index(y, m)

    # Opening tenancies at Dec 2021, with realistic tenure: long in old buildings, short in new.
    leases: list[Lease] = []
    current: dict[str, Lease | None] = {}
    unit_lookup_pid = {u["unit_id"]: u["property_id"] for u in units}
    tenant_seq = 0

    def new_tenant() -> str:
        nonlocal tenant_seq
        tenant_seq += 1
        return f"T{tenant_seq:06d}"

    def payer_type() -> str:
        return rng.choice(["good", "late", "default"], p=[0.93, 0.055, 0.015])

    for u in units:
        p = prop.loc[u["property_id"]]
        fo = p.first_occupied
        if fo > date(2021, 12, 1) or rng.random() < 0.03:  # not built yet, or vacant at the start
            current[u["unit_id"]] = None
            continue
        earliest = max(fo.year + (fo.month - 1) / 12, 2021.9 - (rng.exponential(7) if p.rent_controlled else 3))
        start_t = rng.uniform(earliest, 2021.95)
        sy, sm = int(start_t), int((start_t % 1) * 12) + 1
        start = date(sy, sm, 1)
        if start < fo:
            start = date(fo.year, fo.month, 1)
        rent = market_rent(u, start.year, start.month) * rng.uniform(0.95, 1.03)
        # bring the rent forward anniversary by anniversary to Dec 2021
        for y in range(start.year + 1, 2022):
            rent *= 1 + (guideline(y) if p.rent_controlled else rng.uniform(0.02, 0.05))
        tid = new_tenant()
        lease = Lease(f"L{len(leases) + 1:06d}", u["unit_id"], tid, start, round5(rent), payer=payer_type())
        leases.append(lease)
        current[u["unit_id"]] = lease

    vacancy_start: dict[str, pd.Period] = {
        u: max(MONTHS[0], pd.Period(prop.loc[unit_lookup_pid[u]].first_occupied, "M"))
        for u, ls in current.items() if ls is None}
    roll, ledger_rows = [], []
    balances: dict[str, float] = {}

    for per in MONTHS:
        y, m = per.year, per.month
        soft = y >= 2024
        for u in units:
            uid = u["unit_id"]
            p = prop.loc[u["property_id"]]
            if per < pd.Period(p.first_occupied, "M"):
                continue  # not in the inventory until the building opens
            lease = current[uid]
            mkt = market_rent(u, y, m)

            # Vacant unit: lease up with a probability that falls in a soft market.
            if lease is None:
                months_vacant = (per - vacancy_start[uid]).n
                p_lease = (0.55 if not soft else 0.28) + 0.08 * min(months_vacant, 3)
                if p.year_built >= 2020 and per < pd.Period(f"{p.year_built + 1}-06", "M"):
                    p_lease *= 0.8  # lease-up of a new building
                if rng.random() < p_lease:
                    rent = round5(mkt * rng.uniform(0.96, 1.02) * (0.97 if soft else 1.0))
                    lease = Lease(f"L{len(leases) + 1:06d}", uid, new_tenant(), date(y, m, 1), rent,
                                  payer=payer_type())
                    leases.append(lease)
                    current[uid] = lease
                else:
                    roll.append(dict(month=str(per), unit_id=uid, status="Vacant", lease_id=None,
                                     tenant_id=None, contract_rent=0.0, market_rent=round5(mkt)))
                    continue

            # Anniversary increase.
            if lease.start.month == m and lease.start.year < y:
                inc = guideline(y) if p.rent_controlled else (
                    rng.uniform(0.03, 0.06) if not soft else rng.uniform(0.0, 0.025))
                if p.rent_controlled and rng.random() < 0.12:
                    inc = 0.0  # some landlords skip a year's increase for a tenant
                lease.rent = round5(lease.rent * (1 + inc))

            roll.append(dict(month=str(per), unit_id=uid, status="Occupied", lease_id=lease.lease_id,
                             tenant_id=lease.tenant_id, contract_rent=lease.rent, market_rent=round5(mkt)))

            # Ledger: rent charge, then payment by payer type.
            charge = lease.rent
            ledger_rows.append(dict(month=str(per), tenant_id=lease.tenant_id, lease_id=lease.lease_id,
                                    unit_id=uid, code="RENT", amount=charge))
            if rng.random() < 0.35 and p.year_built < 2020:
                ledger_rows.append(dict(month=str(per), tenant_id=lease.tenant_id, lease_id=lease.lease_id,
                                        unit_id=uid, code="PARK", amount=75.0 if p.cma_code == "535" else 50.0))
                charge += ledger_rows[-1]["amount"]
            bal = balances.get(lease.tenant_id, 0.0) + charge
            if lease.payer == "good":
                pay = bal if rng.random() > 0.01 else 0.0  # pays what is owing; rarely misses a month
            elif lease.payer == "late":
                pay = rng.choice([bal, charge, 0.0], p=[0.55, 0.25, 0.20])
            else:  # default: pays at first, then mostly stops
                months_in = (per - pd.Period(lease.start, "M")).n
                pay = bal if months_in < 3 else (charge if rng.random() < 0.15 else 0.0)
            pay = min(pay, bal)
            if pay:
                ledger_rows.append(dict(month=str(per), tenant_id=lease.tenant_id, lease_id=lease.lease_id,
                                        unit_id=uid, code="PAYMENT", amount=-round(pay, 2)))
            balances[lease.tenant_id] = round(bal - pay, 2)

            # Move-out at month end. Defaulters are more likely to leave (eviction or skip).
            tenure_yrs = (date(y, m, 1) - lease.start).days / 365
            base_p = 0.008 + (0.012 if tenure_yrs < 3 else 0.0) + (0.004 if not p.rent_controlled else 0.0)
            if lease.payer == "default" and balances[lease.tenant_id] > 3 * lease.rent:
                base_p = 0.25
            if rng.random() < base_p:
                lease.end = (per.to_timestamp(how="end")).date()
                owing = balances.get(lease.tenant_id, 0.0)
                if owing > 0:  # what a departed tenant still owes is written off
                    ledger_rows.append(dict(month=str(per), tenant_id=lease.tenant_id, lease_id=lease.lease_id,
                                            unit_id=uid, code="WRITEOFF", amount=-owing))
                    balances[lease.tenant_id] = 0.0
                current[uid] = None
                vacancy_start[uid] = per + 1

    leases_df = pd.DataFrame([dict(lease_id=ls.lease_id, unit_id=ls.unit_id, tenant_id=ls.tenant_id,
                                   lease_start=ls.start, lease_end=ls.end, payer_profile=ls.payer)
                              for ls in leases])
    roll_df = pd.DataFrame(roll)
    ledger_df = pd.DataFrame(ledger_rows)

    # Operating expenses by property-month (GL export).
    unit_prop = units_df.set_index("unit_id")["property_id"]
    rents = ledger_df[ledger_df["code"] == "RENT"]
    rent_by_pm = rents.groupby([rents["unit_id"].map(unit_prop), "month"])["amount"].sum().to_dict()
    gl = []
    for per in MONTHS:
        infl = 1.035 ** ((per.year - 2022) + (per.month - 1) / 12)
        winter = 1.0 + 0.6 * np.cos((per.month - 1) / 12 * 2 * np.pi)
        for _, p in props_df.iterrows():
            if per < pd.Period(p.first_occupied, "M"):
                continue  # costs before opening are capitalized, not operating expenses
            n = p.unit_count
            age_factor = 1.25 if p.year_built < 1980 else (1.0 if p.year_built < 2015 else 0.7)
            tax_rate = {"535": 0.0072, "537": 0.0125, "532": 0.0130}[p.cma_code]
            lines = {
                "Utilities": 120 * n * winter * infl * (1.0 if p.year_built < 2015 else 0.75),
                "Repairs & Maintenance": 105 * n * age_factor * infl * rng.uniform(0.7, 1.4),
                "Property Tax": n * 230_000 * tax_rate / 12 * infl,
                "Insurance": 34 * n * infl * (1.12 if per.year >= 2023 else 1.0),
                "Payroll": 72 * n * infl,
                "Administration": 24 * n * infl,
                "Management Fee": 0.035 * rent_by_pm.get((p.property_id, str(per)), 0.0),
            }
            for line, amt in lines.items():
                gl.append(dict(month=str(per), property_id=p.property_id, gl_category=line,
                               amount=round(float(amt), 2)))
    gl_df = pd.DataFrame(gl)

    # ---- The export defects ---------------------------------------------------------------
    export = roll_df.merge(units_df[["unit_id", "property_id", "unit_type"]], on="unit_id")
    export["unit_type"] = [SPELLINGS[SPELLING_BY_PROPERTY[p]][t]
                           for p, t in zip(export["property_id"], export["unit_type"], strict=True)]
    # one property-month exported in cents
    cents = (export["property_id"] == "P06") & (export["month"] == "2023-07")
    export.loc[cents, ["contract_rent", "market_rent"]] *= 100
    # duplicated rows
    dupes = export.sample(n=37, random_state=seed)
    export = pd.concat([export, dupes]).sort_values(["month", "unit_id"]).reset_index(drop=True)
    # leases that end before they start (keyed in wrong in the PMS)
    bad = leases_df[leases_df["lease_end"].notna()].sample(n=5, random_state=seed).index
    leases_df.loc[bad, "lease_end"] = [ls - pd.Timedelta(days=400) for ls in
                                        pd.to_datetime(leases_df.loc[bad, "lease_start"])]
    leases_df.loc[bad, "lease_end"] = pd.to_datetime(leases_df.loc[bad, "lease_end"]).dt.date

    export = export[["month", "property_id", "unit_id", "unit_type", "status", "lease_id",
                     "tenant_id", "contract_rent", "market_rent"]]
    files = {
        "properties": props_df,
        "units": units_df,
        "leases": leases_df,
        "rent_roll": export,
        "ledger": ledger_df,
        "gl_opex": gl_df,
    }
    for name, df in files.items():
        df.to_csv(out / f"{name}.csv", index=False, lineterminator="\n", float_format="%.2f")
        print(f"  raw_synthetic/{name}.csv: {len(df):,} rows")
    return files


if __name__ == "__main__":
    main()
