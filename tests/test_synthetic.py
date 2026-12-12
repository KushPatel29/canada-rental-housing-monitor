"""The fictional operator's data is reproducible and carries exactly the documented defects."""
import hashlib

import pandas as pd

import generate_portfolio as gp


def _digest(folder):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.glob("*.csv"))}


def test_same_seed_same_files(tmp_path):
    gp.main(tmp_path / "a")
    gp.main(tmp_path / "b")
    assert _digest(tmp_path / "a") == _digest(tmp_path / "b")


def test_documented_defects_are_present(tmp_path):
    files = gp.main(tmp_path / "x")
    roll = files["rent_roll"]
    assert roll.duplicated().sum() == 37
    cents = roll[(roll.property_id == "P06") & (roll.month == "2023-07")]
    assert cents["market_rent"].min() > 50_000
    leases = files["leases"]
    ends = pd.to_datetime(leases["lease_end"])
    assert (ends < pd.to_datetime(leases["lease_start"])).sum() == 5


def test_new_buildings_are_not_rent_controlled(tmp_path):
    props = gp.main(tmp_path / "x")["properties"].set_index("property_id")
    assert not props.loc[["P04", "P07", "P10"], "rent_controlled"].any()
    assert props.drop(["P04", "P07", "P10"])["rent_controlled"].all()
