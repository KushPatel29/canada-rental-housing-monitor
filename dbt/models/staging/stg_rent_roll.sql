-- The monthly rent-roll export, as the property management system wrote it (defects included).
select
    row_number() over ()                                  as export_row,
    month,
    property_id,
    unit_id,
    unit_type                                             as pms_unit_type,
    status,
    nullif(lease_id, '')                                  as lease_id,
    nullif(tenant_id, '')                                 as tenant_id,
    cast(contract_rent as double)                         as contract_rent,
    cast(market_rent as double)                           as market_rent
from {{ synthetic('rent_roll') }}
