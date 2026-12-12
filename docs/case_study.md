# Case study: Canada rental housing monitor

## The brief I set myself

Housing analysts in Canada work on one of two sides of the same market. Public bodies (CMHC,
provincial housing agencies, cities) ask whether renting is getting harder and whether supply is
keeping up. Landlords, REITs and their lenders ask where the rent upside is and whether
collection is slipping. I built one model that answers both, so the market view and the
operator view share the same metro areas, years and definitions.

Before designing it I read analyst postings from CMHC, BC Housing, Brookfield, Oxford/OMERS and
Colliers. They ask for the same things: SQL and a dimensional model behind Power BI, ETL from
property-management systems with data-quality checks, rental-market indicators, landlord KPIs
(occupancy, NOI, loss-to-lease, arrears), and QA before anything is published.

## Approach

1. **Real market data, held to contracts.** Six Statistics Canada tables (CMHC's Rental Market
   Survey, starts and completions, population, family income, new housing prices) and two Bank of
   Canada series, for the 15 largest rental markets from 2015. Each table must match a written
   contract (members, metro areas, value ranges) or the run stops. The contracts earned their
   keep on the first run: StatCan had renamed a dimension in the starts table, and the survey
   income table I first chose covers only 8 of the 15 metros. I switched to the tax-based family
   file, which covers all of them.
2. **A fictional landlord that behaves like a real one.** 12 GTA buildings and 1,604 units,
   2022–2025, generated from a fixed seed under Ontario's rent-control rules: guideline caps on
   renewals, the exemption for units first occupied after 15 November 2018, and reset to market
   on turnover. Its exports carry the defects a real property-management system produces.
3. **One dbt model on DuckDB** with staging, intermediate and mart layers, 30 data tests
   (including rent roll reconciles to ledger, controlled increases stay within the guideline,
   and NOI identity), and 15 Python tests that recompute the KPIs independently.
4. **Power BI**: a star schema and DAX measures written as ratios of sums, so a rate rolls up
   correctly from a building-month to the portfolio.

## Findings

**Affordability got worse everywhere before it eased.** From 2019 to 2023 the average
purpose-built 2-bedroom rent rose faster than the median family's income in all 15 metros. The
widest gaps were Calgary (rent +31%, income +9%), Halifax (+35% against +16%) and
Kitchener-Cambridge-Waterloo (+34% against +13%). Vancouver (24%) and Toronto (23%) take the
largest share of income; Québec City (11%) and Montréal (12%) the smallest.

**The market turned in 2024 and 2025.** Vacancy rose in every metro from 2023 to 2025. Eleven
of the 15 are now above the 3% level usually read as balanced, led by Kelowna (6.3%) and
Calgary (5.0%), and Toronto sits at 3.0%. Rent growth slowed most in the GTA: Toronto +4% and Hamilton +2.5%
over two years, against about +23% in Montréal and Québec City, which started from much lower
rents.

**The GTA is building less just as the market eases.** Over 2023–2025 Toronto completed 24
homes per 100 new residents, Hamilton 21 and Oshawa 15, against a rule of thumb of about 40
(one home per 2.5 people). Starts fell 45% from 2023 to 2025 in Toronto and Oshawa and 15% in
Hamilton, while they rose 41% in Calgary, 62% in Edmonton and 82% in Montréal. Today's looser
GTA market rests on completions from projects started in 2021–2023; the pipeline behind them is
thinner.

**What the fictional landlord shows.** Its in-place rents are $2.78M a year below market.
Rent-controlled units are 69% of its occupied units but hold 88% of that gap, and with about 18%
of units turning over each year it can only capture the gap slowly. In the model, once asking
rents flatten, same-property NOI growth drops from 5.0% in 2023 to 2.1%. Occupancy stays near
97–99%, bad debt at or below 0.5% of rent, and NOI margin near 64%.

## What I would tell each reader

- **A housing agency or city:** track starts against population growth, not completions alone.
  Completions describe decisions made three years ago; starts describe the next three years.
- **A landlord or REIT:** in Ontario, loss-to-lease in rent-controlled units is real value but
  slow value. Underwrite it against your own turnover rate, not against market rent alone.
- **A lender or insurer:** a rising vacancy rate and falling starts together mean rents can
  soften now and tighten again later; stress tests should cover both.

## Limits

- CMHC's survey covers purpose-built rentals in October; it misses condos rented out and
  secondary suites, and its averages include sitting tenants, so they lag asking rents.
- Family income is median total income before tax for census families, from tax returns, and
  ends in 2023. Renters earn less than the median family.
- The landlord is fictional. Its numbers show what the model measures, not what a real operator
  earns.
