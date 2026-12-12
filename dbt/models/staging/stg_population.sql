select
    cma_code,
    cast(period as integer)     as year,
    try_cast(value as double)   as population,
    nullif(status, '')          as statcan_status
from {{ silver('population') }}
