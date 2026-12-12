"""Every public source the project reads, and the contract each one is held to.

The market half of this project uses only official Canadian data:

* CMHC's Rental Market Survey and housing starts, as Statistics Canada republishes them
  (tables 34-10-xxxx), plus StatCan's population, income and new-housing-price tables.
* The Bank of Canada's Valet API for the 5-year conventional mortgage rate and the policy rate.

Each StatCan table is downloaded whole (the "full table CSV"), kept byte for byte in
data/raw/, and then filtered by the members named here. A member that is not in the file
stops the run with a list of the members that are, so a renamed category is fixed on
purpose instead of silently dropping rows.

Licence: Statistics Canada Open Licence; Bank of Canada terms of use (attribution).
"""
from __future__ import annotations

# The 15 largest rental markets, by CMA code (the last three digits of a CMA's DGUID).
# Ottawa-Gatineau is published in two parts in some tables; we keep the Ontario part (505).
TARGET_CMAS: dict[str, str] = {
    "535": "Toronto",
    "462": "Montréal",
    "933": "Vancouver",
    "825": "Calgary",
    "835": "Edmonton",
    "505": "Ottawa-Gatineau (Ontario part)",
    "421": "Québec",
    "602": "Winnipeg",
    "537": "Hamilton",
    "541": "Kitchener-Cambridge-Waterloo",
    "555": "London",
    "205": "Halifax",
    "532": "Oshawa",
    "935": "Victoria",
    "915": "Kelowna",
}

# Some tables publish Ottawa-Gatineau as a whole (505) and others by provincial part; the
# Ontario part's DGUID ends in 35505. Both map to 505 (a duplicate would stop the run).
CMA_ALIASES: dict[str, str] = {"35505": "505"}

# CMAs that make up the operator's footprint (the synthetic portfolio lives here).
GTA_CMAS = ["535", "537", "532"]

FIRST_YEAR = 2015

STATCAN_TABLES: dict[str, dict] = {
    "rent": {
        "pid": "34100133",
        "title_has": ["average rents"],
        "frequency": "annual",
        # dimension -> accepted member names, first one present wins
        "filters": {
            "Type of structure": [
                "Row and apartment structures of three units and over",
                "Apartment structures of three units and over",
            ],
        },
        "keep_dims": ["Type of unit"],
        "value_range": (200, 6000),
        "unit": "dollars per month",
    },
    "vacancy": {
        "pid": "34100127",
        "title_has": ["vacancy rates"],
        "frequency": "annual",
        "filters": {},
        "keep_dims": [],
        "value_range": (0, 30),
        "unit": "percent",
    },
    "starts": {
        "pid": "34100154",
        "title_has": ["housing starts"],
        "frequency": "monthly",
        "filters": {
            "Housing estimates": ["Housing starts"],
            "Type of unit": ["Total units"],
        },
        "keep_dims": [],
        "value_range": (0, 20000),
        "unit": "units",
    },
    "completions": {
        "pid": "34100154",
        "title_has": ["housing starts"],
        "frequency": "monthly",
        "filters": {
            "Housing estimates": ["Housing completions"],
            "Type of unit": ["Total units"],
        },
        "keep_dims": [],
        "value_range": (0, 20000),
        "unit": "units",
    },
    "population": {
        "pid": "17100148",
        "title_has": ["population estimates"],
        "frequency": "annual",
        "filters": {
            "Gender": ["Total - gender", "Both sexes"],
            "Age group": ["All ages", "Total - age"],
        },
        "keep_dims": [],
        "value_range": (10_000, 10_000_000),
        "unit": "persons",
    },
    "income": {
        # T1 family file (tax returns): covers every CMA. Table 11-10-0190 (survey) covers
        # only the eight largest, so it cannot give Hamilton, Oshawa or Victoria.
        "pid": "11100009",
        "title_has": ["income"],
        "frequency": "annual",
        "filters": {
            "Family type": [
                "Census families including couple families and lone-parent families",
                "All census families",
                "Total all families",
            ],
            "Income characteristics": ["Median after-tax income", "Median total income"],
        },
        "keep_dims": [],
        "value_range": (10_000, 300_000),
        "unit": "dollars per year",
    },
    "nhpi": {
        "pid": "18100205",
        "title_has": ["new housing price"],
        "frequency": "monthly",
        "filters": {
            "New housing price indexes": ["Total (house and land)"],
        },
        "keep_dims": [],
        "value_range": (20, 300),
        "unit": "index",
    },
}

BOC_SERIES: dict[str, dict] = {
    "mortgage_5y": {
        "series": "V80691335",
        "label": "Chartered bank 5-year conventional mortgage rate",
        "value_range": (1, 15),
    },
    "policy_rate": {
        "series": "V39079",
        "label": "Target for the overnight rate",
        "value_range": (0, 10),
    },
}

STATCAN_WDS = "https://www150.statcan.gc.ca/t1/wds/rest/getFullTableDownloadCSV/{pid}/en"
BOC_VALET = "https://www.bankofcanada.ca/valet/observations/{series}/json?start_date={start}-01-01"

# Ontario's rent increase guideline (Residential Tenancies Act), per ontario.ca.
# Units first occupied after 15 November 2018 are exempt.
ONTARIO_GUIDELINE = {
    2018: 0.018, 2019: 0.018, 2020: 0.022, 2021: 0.0,
    2022: 0.012, 2023: 0.025, 2024: 0.025, 2025: 0.025, 2026: 0.021,
}
RENT_CONTROL_CUTOFF = "2018-11-15"
