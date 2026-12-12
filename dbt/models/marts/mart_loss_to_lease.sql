-- Gold: where the rent upside sits, at the latest month. In-place rent against the operator's
-- own market rent, and against CMHC's average rent for the same CMA and unit type.
with latest as (
    select max(month) as month from {{ ref('int_rent_roll_checked') }}
),

occ as (
    select r.*, p.cma_code, p.rent_controlled, p.property_name
    from {{ ref('int_rent_roll_checked') }} r
    join {{ ref('stg_properties') }} p using (property_id)
    where r.month = (select month from latest) and r.status = 'Occupied'
),

tenure as (
    select lease_id, lease_start from {{ ref('stg_leases') }}
),

cmhc as (
    select cma_code, unit_type, avg_rent as cmhc_avg_rent, year as cmhc_year
    from {{ ref('stg_market_rent') }}
    qualify year = max(year) over ()
)

select
    o.property_id,
    any_value(o.property_name)                                         as property_name,
    any_value(o.cma_code)                                              as cma_code,
    any_value(o.rent_controlled)                                       as rent_controlled,
    o.unit_type,
    any_value(o.month)                                                 as as_of_month,
    count(*)                                                           as occupied_units,
    avg(o.contract_rent)                                               as avg_in_place_rent,
    avg(o.market_rent)                                                 as avg_market_rent,
    avg(o.market_rent - o.contract_rent)                               as avg_gap_per_unit,
    sum(o.market_rent - o.contract_rent) * 12                          as annual_mark_to_market,
    avg(date_diff('month', t.lease_start, o.month_start)) / 12         as avg_tenure_years,
    any_value(c.cmhc_avg_rent)                                         as cmhc_avg_rent,
    any_value(c.cmhc_year)                                             as cmhc_year,
    avg(o.contract_rent) / any_value(c.cmhc_avg_rent) - 1              as in_place_vs_cmhc
from occ o
left join tenure t using (lease_id)
left join cmhc c on c.cma_code = o.cma_code and c.unit_type = o.unit_type
group by o.property_id, o.unit_type
order by annual_mark_to_market desc
