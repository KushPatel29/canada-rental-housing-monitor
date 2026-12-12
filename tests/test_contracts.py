"""The silver contracts accept the publishers' shape and stop on anything else."""
import pandas as pd
import pytest

import extract
import make_fixtures
from extract import ContractError


@pytest.fixture()
def raw(tmp_path):
    frames = make_fixtures.make(tmp_path / "raw")
    return tmp_path / "raw", frames


def test_fixtures_pass_and_ignore_non_cma_rows(raw, tmp_path):
    raw_dir, _ = raw
    extract.main(raw_dir, tmp_path / "silver")
    rent = pd.read_csv(tmp_path / "silver" / "rent.csv", dtype={"cma_code": str})
    assert set(rent["cma_code"]) == set(extract.TARGET_CMAS)
    assert rent["period"].min() == extract.FIRST_YEAR
    assert set(rent["type_of_unit"]) == {"Bachelor units", "One bedroom units",
                                         "Two bedroom units", "Three bedroom units"}


def test_wrong_table_title_stops_the_run(raw, tmp_path):
    raw_dir, frames = raw
    make_fixtures.write_statcan(raw_dir, "34100127", frames["34100127"], title="Labour force characteristics")
    with pytest.raises(ContractError, match="title"):
        extract.main(raw_dir, tmp_path / "silver")


def test_renamed_member_stops_the_run_and_lists_members(raw, tmp_path):
    raw_dir, frames = raw
    df = frames["34100133"].replace("Row and apartment structures of three units and over", "Renamed structures")
    make_fixtures.write_statcan(raw_dir, "34100133", df)
    with pytest.raises(ContractError, match="Renamed structures"):
        extract.main(raw_dir, tmp_path / "silver")


def test_missing_cma_stops_the_run(raw, tmp_path):
    raw_dir, frames = raw
    df = frames["34100127"]
    make_fixtures.write_statcan(raw_dir, "34100127", df[~df["DGUID"].str.endswith("915")])
    with pytest.raises(ContractError, match="Kelowna"):
        extract.main(raw_dir, tmp_path / "silver")


def test_implausible_value_stops_the_run(raw, tmp_path):
    raw_dir, frames = raw
    df = frames["34100127"].copy()
    in_scope = df.index[(df["DGUID"] == "2021S0503535") & (df["REF_DATE"] == "2020")]
    df.loc[in_scope, "VALUE"] = 55.0
    make_fixtures.write_statcan(raw_dir, "34100127", df)
    with pytest.raises(ContractError, match="outside"):
        extract.main(raw_dir, tmp_path / "silver")


def test_duplicate_rows_stop_the_run(raw, tmp_path):
    raw_dir, frames = raw
    df = frames["34100127"]
    make_fixtures.write_statcan(raw_dir, "34100127", pd.concat([df, df.iloc[[3]]]))
    with pytest.raises(ContractError, match="duplicate"):
        extract.main(raw_dir, tmp_path / "silver")


def test_unplanned_dimension_stops_the_run(raw, tmp_path):
    raw_dir, frames = raw
    df = frames["34100127"].copy()
    df.insert(3, "Type of unit", "Two bedroom units")
    df.loc[df.index[::2], "Type of unit"] = "One bedroom units"
    make_fixtures.write_statcan(raw_dir, "34100127", df)
    with pytest.raises(ContractError, match="unplanned dimension"):
        extract.main(raw_dir, tmp_path / "silver")


def test_ottawa_ontario_part_maps_to_505():
    # The Ontario part's DGUID carries the province code (35) in front of the CMA code.
    out = extract.cma_code(pd.Series(["2016S050335505", "2021S0503535", "2021A000011124"]))
    assert out.iloc[0] == "505"
    assert out.iloc[1] == "535"
    assert pd.isna(out.iloc[2])
