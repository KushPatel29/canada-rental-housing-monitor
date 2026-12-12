select distinct
    month_start                                   as month_start,
    month,
    year(month_start)                             as year,
    quarter(month_start)                          as quarter,
    strftime(month_start, '%b %Y')                as month_label
from {{ ref('int_rent_roll_checked') }}
order by month_start
