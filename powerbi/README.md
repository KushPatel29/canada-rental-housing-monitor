# Power BI report: build guide

The report is built on the Gold CSVs in `../data/gold`, which CI refreshes every month. Nothing
here needs a gateway or a paid licence: Power BI Desktop (free) is enough.

## Star schema

```
                    dim_month (date table, month_start)
                         |
 dim_property --- mart_portfolio_month ---(cma_code)--- dim_cma --- mart_market_cma_year
      |                                                    |
   dim_unit                                    mart_new_lease_vs_market
      |
 mart_loss_to_lease (latest month, property x unit type)
```

| Table | Grain | Lens |
|---|---|---|
| `mart_portfolio_month` | property × month | Fictional operator: rent roll, ledger, GL |
| `mart_loss_to_lease` | property × unit type, latest month | Fictional operator |
| `mart_market_cma_year` | CMA × year | Real: CMHC, StatCan, Bank of Canada |
| `mart_new_lease_vs_market` | CMA × year × unit type | Bridge between the two |
| `mart_data_quality` | defect | The export defects the pipeline caught |
| `dim_property`, `dim_unit`, `dim_cma`, `dim_month` | one row per key | Dimensions |

Relationships (all single direction, one-to-many from the dimension):

- `dim_property[property_id]` → `mart_portfolio_month`, `mart_loss_to_lease`, `dim_unit`
- `dim_month[month_start]` → `mart_portfolio_month[month_start]`
- `dim_cma[cma_code]` → `mart_market_cma_year`, `mart_new_lease_vs_market`, `dim_property`

## Build it in 15 minutes

1. **Get data → Text/CSV** for each file in `data/gold`. Set `cma_code` and `property_id` to
   Text, `month_start` to Date, the money columns to Fixed decimal.
2. Make the relationships above in Model view. Mark `dim_month` as the date table on `month_start`.
3. Create a table called `_Measures` and paste in [`measures.dax`](measures.dax).
4. **View → Themes → Browse for themes**, pick [`theme.json`](theme.json).
5. Build the four pages below.

## Pages

1. **Market monitor (real data).** CMA slicer. Cards for 2-bedroom rent, vacancy, rent-to-income
   and completions per 100 new residents. Rent and vacancy as two separate line charts (never one
   chart with two axes). A bar chart of rent-to-income by CMA with a 30% constant line.
2. **Portfolio performance (fictional operator).** Cards for NOI, NOI margin, economic occupancy
   and same-property NOI growth. A waterfall from GPR to NOI: loss-to-lease, vacancy loss, bad debt,
   other income, opex. A matrix of buildings × KPIs with conditional formatting.
3. **Revenue upside and risk.** Loss-to-lease by building, split by rent-controlled and exempt.
   Arrears aging as a stacked column by month. New-lease rent growth against CMHC rent growth.
4. **Data quality.** The `mart_data_quality` table, so a reader sees what was fixed and why.

Every page carries a text box that says which data is real and which is fictional.
