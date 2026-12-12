select
    cma_code,
    cast(period as date)        as month,
    try_cast(value as double)   as nhpi_total,
    nullif(status, '')          as statcan_status
from {{ silver('nhpi') }}
