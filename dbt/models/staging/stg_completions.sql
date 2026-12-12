select
    cma_code,
    cast(period as date)        as month,
    try_cast(value as double)   as completions_units,
    nullif(status, '')          as statcan_status
from {{ silver('completions') }}
