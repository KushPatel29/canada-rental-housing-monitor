-- Gold: are the operator's new leases moving with the market? Average rent on leases signed
-- in each year (synthetic) against CMHC's average-rent growth for the same CMA (real).
with signed as (
    select
        p.cma_code,
        year(r.month_start)              as year,
        r.unit_type,
        avg(r.contract_rent)             as avg_new_lease_rent,
        count(*)                         as new_leases
    from {{ ref('int_rent_roll_checked') }} r
    join {{ ref('stg_leases') }} l using (lease_id)
    join {{ ref('stg_properties') }} p using (property_id)
    where strftime(l.lease_start, '%Y-%m') = r.month
      and p.rent_controlled             -- like-for-like: older stock, as CMHC's universe mostly is
    group by all
)

select
    s.cma_code,
    c.cma_name,
    s.year,
    s.unit_type,
    s.new_leases,
    s.avg_new_lease_rent,
    s.avg_new_lease_rent / lag(s.avg_new_lease_rent) over w - 1  as new_lease_rent_growth,
    m.avg_rent                                                   as cmhc_avg_rent,
    m.avg_rent / lag(m.avg_rent) over w - 1                      as cmhc_rent_growth,
    v.vacancy_rate                                               as cmhc_vacancy_rate
from signed s
join {{ ref('cma_reference') }} c using (cma_code)
left join {{ ref('stg_market_rent') }} m
       on m.cma_code = s.cma_code and m.year = s.year and m.unit_type = s.unit_type
left join {{ ref('stg_vacancy') }} v on v.cma_code = s.cma_code and v.year = s.year
window w as (partition by s.cma_code, s.unit_type order by s.year)
order by s.cma_code, s.unit_type, s.year
