-- One row per property and month: the rent roll, the ledger and the GL side by side.
with roll as (
    select
        property_id,
        month,
        any_value(month_start)                                               as month_start,
        count(*)                                                             as units,
        count(*) filter (where status = 'Occupied')                          as occupied_units,
        sum(market_rent)                                                     as gross_potential_rent,
        sum(market_rent - contract_rent) filter (where status = 'Occupied')  as loss_to_lease,
        sum(market_rent) filter (where status = 'Vacant')                    as vacancy_loss,
        sum(contract_rent) filter (where status = 'Occupied')                as in_place_rent
    from {{ ref('int_rent_roll_checked') }}
    group by property_id, month
),

ledger as (
    select
        u.property_id,
        l.month,
        sum(l.amount) filter (where l.code = 'RENT')        as rent_charged,
        sum(l.amount) filter (where l.code = 'PARK')        as other_income,
        -sum(l.amount) filter (where l.code = 'PAYMENT')    as collected,
        -sum(l.amount) filter (where l.code = 'WRITEOFF')   as bad_debt
    from {{ ref('stg_ledger') }} l
    join {{ ref('stg_units') }} u using (unit_id)
    group by u.property_id, l.month
),

arrears as (
    select
        u.property_id,
        t.month,
        sum(greatest(t.balance, 0))  as arrears,
        sum(t.aged_0_30)             as aged_0_30,
        sum(t.aged_31_60)            as aged_31_60,
        sum(t.aged_61_90)            as aged_61_90,
        sum(t.aged_over_90)          as aged_over_90
    from {{ ref('int_tenant_month') }} t
    join {{ ref('stg_units') }} u using (unit_id)
    group by u.property_id, t.month
),

moves as (
    select
        u.property_id,
        strftime(l.lease_start, '%Y-%m') as month,
        count(*)                         as move_ins
    from {{ ref('stg_leases') }} l
    join {{ ref('stg_units') }} u using (unit_id)
    group by all
),

opex as (
    select property_id, month, sum(amount) as operating_expenses
    from {{ ref('stg_gl_opex') }}
    group by all
)

select
    r.property_id,
    r.month,
    r.month_start,
    r.units,
    r.occupied_units,
    r.gross_potential_rent,
    coalesce(r.loss_to_lease, 0)                              as loss_to_lease,
    coalesce(r.vacancy_loss, 0)                               as vacancy_loss,
    coalesce(r.in_place_rent, 0)                              as in_place_rent,
    coalesce(l.rent_charged, 0)                               as rent_charged,
    coalesce(l.other_income, 0)                               as other_income,
    coalesce(l.collected, 0)                                  as collected,
    coalesce(l.bad_debt, 0)                                   as bad_debt,
    coalesce(a.arrears, 0)                                    as arrears,
    coalesce(a.aged_0_30, 0)                                  as aged_0_30,
    coalesce(a.aged_31_60, 0)                                 as aged_31_60,
    coalesce(a.aged_61_90, 0)                                 as aged_61_90,
    coalesce(a.aged_over_90, 0)                               as aged_over_90,
    coalesce(m.move_ins, 0)                                   as move_ins,
    coalesce(o.operating_expenses, 0)                         as operating_expenses
from roll r
left join ledger l  using (property_id, month)
left join arrears a using (property_id, month)
left join moves m   using (property_id, month)
left join opex o    using (property_id, month)
