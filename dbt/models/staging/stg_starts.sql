select
    cma_code,
    cast(period as date)        as month,
    try_cast(value as double)   as starts_units,
    nullif(status, '')          as statcan_status
from {{ silver('starts') }}
