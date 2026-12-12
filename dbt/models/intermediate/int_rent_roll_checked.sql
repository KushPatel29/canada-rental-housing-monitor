-- The rent roll after the export is checked. Every export row ends up either here (kept, maybe
-- corrected) or only in int_dq_log (dropped), never silently lost: a test reconciles the counts.
with raw as (
    select * from {{ ref('stg_rent_roll') }}
),

dupes as (
    select
        *,
        row_number() over (
            partition by month, unit_id, status, lease_id, contract_rent, market_rent
            order by export_row
        ) > 1 as is_duplicate
    from raw
),

-- A property-month whose rents sit about 100x the property's usual level was exported in cents.
scale as (
    select
        property_id,
        month,
        median(market_rent) / median(median(market_rent)) over (partition by property_id) as level_ratio
    from dupes
    where not is_duplicate
    group by property_id, month
),

typed as (
    select
        d.*,
        m.unit_type                                   as mapped_unit_type,
        u.unit_type                                   as master_unit_type,
        s.level_ratio between 80 and 120              as in_cents
    from dupes d
    left join {{ ref('unit_type_map') }} m on m.pms_spelling = d.pms_unit_type
    left join {{ ref('stg_units') }} u on u.unit_id = d.unit_id
    left join scale s on s.property_id = d.property_id and s.month = d.month
)

select
    export_row,
    month,
    cast(month || '-01' as date)                                       as month_start,
    property_id,
    unit_id,
    master_unit_type                                                   as unit_type,
    status,
    lease_id,
    tenant_id,
    case when in_cents then contract_rent / 100 else contract_rent end as contract_rent,
    case when in_cents then market_rent / 100 else market_rent end     as market_rent,
    in_cents                                                           as corrected_from_cents
from typed
where not is_duplicate
  and mapped_unit_type is not null
  and mapped_unit_type = master_unit_type
