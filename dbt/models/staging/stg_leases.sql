select
    lease_id, unit_id, tenant_id,
    cast(lease_start as date)            as lease_start,
    cast(nullif(lease_end, '') as date)  as lease_end,
    payer_profile
from {{ synthetic('leases') }}
