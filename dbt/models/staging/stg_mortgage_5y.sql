select cast(date as date) as obs_date, cast(value as double) as rate_pct
from {{ silver('mortgage_5y') }}
