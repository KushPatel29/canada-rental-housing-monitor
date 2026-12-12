-- The fictional operator's property master (synthetic).
select
    property_id,
    property_name,
    municipality,
    cma_code,
    cast(year_built as integer)        as year_built,
    cast(first_occupied as date)       as first_occupied,
    cast(rent_controlled as boolean)   as rent_controlled,
    cast(unit_count as integer)        as unit_count
from {{ synthetic('properties') }}
