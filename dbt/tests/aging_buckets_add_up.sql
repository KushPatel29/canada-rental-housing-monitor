-- The four arrears buckets always add up to what the tenant owes.
select tenant_id, month, balance, aged_0_30 + aged_31_60 + aged_61_90 + aged_over_90 as bucketed
from {{ ref('int_tenant_month') }}
where abs(greatest(balance, 0) - (aged_0_30 + aged_31_60 + aged_61_90 + aged_over_90)) > 0.01
