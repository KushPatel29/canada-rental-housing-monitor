-- One row per defect the checks found, with what was done about it.
with rr as (
    select
        r.*,
        row_number() over (
            partition by r.month, r.unit_id, r.status, r.lease_id, r.contract_rent, r.market_rent
            order by r.export_row
        ) > 1 as is_duplicate,
        m.unit_type as mapped_unit_type,
        u.unit_type as master_unit_type
    from {{ ref('stg_rent_roll') }} r
    left join {{ ref('unit_type_map') }} m on m.pms_spelling = r.pms_unit_type
    left join {{ ref('stg_units') }} u on u.unit_id = r.unit_id
)

select 'rent_roll' as source, cast(export_row as varchar) as record_id, month, property_id,
       'duplicate_row' as defect, 'dropped' as action
from rr where is_duplicate

union all
select 'rent_roll', cast(export_row as varchar), month, property_id,
       'unknown_unit_type', 'dropped'
from rr where not is_duplicate and mapped_unit_type is null

union all
select 'rent_roll', cast(export_row as varchar), month, property_id,
       'unit_type_disagrees_with_master', 'dropped'
from rr where not is_duplicate and mapped_unit_type <> master_unit_type

union all
select 'rent_roll', cast(export_row as varchar), month, property_id,
       'rent_in_cents', 'divided by 100'
from {{ ref('int_rent_roll_checked') }} where corrected_from_cents

union all
select 'leases', l.lease_id, strftime(l.lease_start, '%Y-%m'), u.property_id,
       'lease_end_before_start', 'end date ignored; occupancy taken from the rent roll'
from {{ ref('stg_leases') }} l
join {{ ref('stg_units') }} u using (unit_id)
where l.lease_end < l.lease_start
