"""Gold has two implementations: dbt computes it in SQL, these tests recompute it in pandas
straight from silver and the raw synthetic exports, and the two must agree."""
import numpy as np
import pandas as pd
import pytest

from conftest import GOLD, SILVER, SYNTHETIC

pytestmark = pytest.mark.skipif(not (GOLD / "mart_portfolio_month.csv").exists(),
                                reason="run dbt build first")


@pytest.fixture(scope="module")
def clean_roll():
    roll = pd.read_csv(SYNTHETIC / "rent_roll.csv", dtype=str)
    for c in ["contract_rent", "market_rent"]:
        roll[c] = roll[c].astype(float)
    roll = roll.drop_duplicates(["month", "unit_id", "status", "lease_id", "contract_rent", "market_rent"])
    level = roll.groupby(["property_id", "month"])["market_rent"].median()
    ratio = level / level.groupby("property_id").transform("median")
    cents = ratio[(ratio > 80) & (ratio < 120)].index
    idx = roll.set_index(["property_id", "month"]).index.isin(cents)
    roll.loc[idx, ["contract_rent", "market_rent"]] /= 100
    return roll


def test_portfolio_month_matches_pandas(clean_roll):
    gold = pd.read_csv(GOLD / "mart_portfolio_month.csv").set_index(["property_id", "month"]).sort_index()
    occ = clean_roll["status"].eq("Occupied")
    g = clean_roll.assign(
        occupied=occ,
        ltl=np.where(occ, clean_roll.market_rent - clean_roll.contract_rent, 0.0),
        vac=np.where(~occ, clean_roll.market_rent, 0.0),
    ).groupby(["property_id", "month"]).agg(
        units=("unit_id", "size"), occupied=("occupied", "sum"), gpr=("market_rent", "sum"),
        ltl=("ltl", "sum"), vac=("vac", "sum")).sort_index()
    assert (gold["units"] == g["units"]).all()
    assert (gold["occupied_units"] == g["occupied"]).all()
    np.testing.assert_allclose(gold["gross_potential_rent"], g["gpr"], atol=0.01)
    np.testing.assert_allclose(gold["loss_to_lease"], g["ltl"], atol=0.01)
    np.testing.assert_allclose(gold["vacancy_loss"], g["vac"], atol=0.01)


def test_noi_matches_pandas():
    gold = pd.read_csv(GOLD / "mart_portfolio_year.csv").set_index("year")
    ledger = pd.read_csv(SYNTHETIC / "ledger.csv")
    gl = pd.read_csv(SYNTHETIC / "gl_opex.csv")
    ledger["year"] = ledger["month"].str[:4].astype(int)
    gl["year"] = gl["month"].str[:4].astype(int)
    income = ledger[ledger.code.isin(["RENT", "PARK", "WRITEOFF"])].groupby("year")["amount"].sum()
    noi = income - gl.groupby("year")["amount"].sum()
    np.testing.assert_allclose(gold["net_operating_income"], noi.loc[gold.index], rtol=1e-9)


def test_market_ratios_match_pandas():
    gold = pd.read_csv(GOLD / "mart_market_cma_year.csv", dtype={"cma_code": str})
    rent = pd.read_csv(SILVER / "rent.csv", dtype={"cma_code": str})
    inc = pd.read_csv(SILVER / "income.csv", dtype={"cma_code": str})
    two = rent[rent.type_of_unit.str.lower().str.startswith("two bedroom")]
    m = two.merge(inc, on=["cma_code", "period"], suffixes=("_rent", "_inc")).dropna(subset=["value_rent", "value_inc"])
    m["r2i"] = 12 * m.value_rent / m.value_inc
    check = m.merge(gold, left_on=["cma_code", "period"], right_on=["cma_code", "year"])
    assert len(check) > 0
    np.testing.assert_allclose(check["rent_to_income_2br"], check["r2i"], rtol=1e-9)


def test_vacancy_gap_is_against_three_percent():
    gold = pd.read_csv(GOLD / "mart_market_cma_year.csv").dropna(subset=["vacancy_rate"])
    np.testing.assert_allclose(gold["vacancy_gap_to_balanced"], gold["vacancy_rate"] - 3.0)
