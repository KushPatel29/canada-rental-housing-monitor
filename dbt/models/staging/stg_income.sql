select
    cma_code,
    cast(period as integer)     as year,
    try_cast(value as double)   as median_after_tax_income,
    nullif(status, '')          as statcan_status
from {{ silver('income') }}
