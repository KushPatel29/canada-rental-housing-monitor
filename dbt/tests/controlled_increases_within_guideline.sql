-- Ontario rent control: for a sitting tenant in a unit first occupied before 15 Nov 2018,
-- a rent increase may not exceed that year's guideline (rents are rounded to $5, hence $2.50).
with r as (
    select
        r.lease_id,
        r.month_start,
        r.contract_rent,
        lag(r.contract_rent) over (partition by r.lease_id order by r.month_start) as prev_rent
    from {{ ref('int_rent_roll_checked') }} r
    join {{ ref('stg_properties') }} p using (property_id)
    where p.rent_controlled and r.status = 'Occupied'
)
select r.*, g.guideline_rate
from r
join {{ ref('rent_guideline') }} g on g.year = year(r.month_start)
where r.prev_rent is not null
  and r.contract_rent > r.prev_rent * (1 + g.guideline_rate) + 2.5
