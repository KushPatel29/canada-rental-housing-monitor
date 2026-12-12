-- Tenant ledger: charges (RENT, PARK) are positive; PAYMENT and WRITEOFF are negative.
select month, tenant_id, lease_id, unit_id, code, cast(amount as double) as amount
from {{ synthetic('ledger') }}
