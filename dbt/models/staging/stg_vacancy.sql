select
    cma_code,
    cast(period as integer)     as year,
    try_cast(value as double)   as vacancy_rate,
    nullif(status, '')          as statcan_status
from {{ silver('vacancy') }}
