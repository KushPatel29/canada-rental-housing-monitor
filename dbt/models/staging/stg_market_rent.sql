-- CMHC Rental Market Survey average rent (October survey), row and apartment structures of 3+ units.
select
    cma_code,
    cast(period as integer)                                  as year,
    case
        when type_of_unit ilike 'bachelor%'      then 'Bachelor'
        when type_of_unit ilike 'one bedroom%'   then '1 Bedroom'
        when type_of_unit ilike 'two bedroom%'   then '2 Bedroom'
        when type_of_unit ilike 'three bedroom%' then '3 Bedroom'
    end                                                      as unit_type,
    try_cast(value as double)                                as avg_rent,
    nullif(status, '')                                       as statcan_status
from {{ silver('rent') }}
where regexp_matches(lower(type_of_unit), '^(bachelor|one bedroom|two bedroom|three bedroom)')
