-- Each tenant's ledger by month, with the running balance and its age.
-- Payments clear the oldest charges first, so whatever is owed is made of the most recent
-- charges. Walking back from the current month: the balance up to this month's charges is
-- 0-30 days old, the next slice is 31-60, then 61-90, and the rest is over 90.
with monthly as (
    select
        tenant_id,
        any_value(unit_id)                                          as unit_id,
        month,
        sum(amount) filter (where code in ('RENT', 'PARK'))         as charges,
        -sum(amount) filter (where code = 'PAYMENT')                as payments,
        -sum(amount) filter (where code = 'WRITEOFF')               as written_off
    from {{ ref('stg_ledger') }}
    group by tenant_id, month
),

running as (
    select
        *,
        sum(coalesce(charges, 0) - coalesce(payments, 0) - coalesce(written_off, 0))
            over (partition by tenant_id order by month)                         as balance,
        coalesce(charges, 0)                                                      as c0,
        coalesce(lag(charges, 1) over (partition by tenant_id order by month), 0) as c1,
        coalesce(lag(charges, 2) over (partition by tenant_id order by month), 0) as c2
    from monthly
)

select
    tenant_id,
    unit_id,
    month,
    coalesce(charges, 0)                                   as charges,
    coalesce(payments, 0)                                  as payments,
    coalesce(written_off, 0)                               as written_off,
    round(balance, 2)                                      as balance,
    round(least(greatest(balance, 0), c0), 2)              as aged_0_30,
    round(least(greatest(balance - c0, 0), c1), 2)         as aged_31_60,
    round(least(greatest(balance - c0 - c1, 0), c2), 2)    as aged_61_90,
    round(greatest(balance - c0 - c1 - c2, 0), 2)          as aged_over_90
from running
