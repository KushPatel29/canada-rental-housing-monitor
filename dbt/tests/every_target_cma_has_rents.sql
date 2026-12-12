{{ config(severity = 'warn') }}
-- Every target CMA should have a 2-bedroom average rent in every survey year. CMHC suppresses
-- cells it cannot estimate reliably; any gap is reported (as a warning), never filled in.
select cma_code, cma_name, year
from {{ ref('mart_market_cma_year') }}
where avg_rent_2br is null
