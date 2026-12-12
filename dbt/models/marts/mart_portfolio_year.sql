-- Gold: the portfolio by year, with same-property NOI growth (properties open all of both years).
with y as (
    select
        property_id,
        cast(left(month, 4) as integer)   as year,
        count(*)                          as months,
        avg(physical_occupancy)           as physical_occupancy,
        sum(gross_potential_rent)         as gross_potential_rent,
        sum(loss_to_lease)                as loss_to_lease,
        sum(vacancy_loss)                 as vacancy_loss,
        sum(bad_debt)                     as bad_debt,
        sum(effective_gross_income)       as effective_gross_income,
        sum(operating_expenses)           as operating_expenses,
        sum(net_operating_income)         as net_operating_income,
        sum(move_ins)                     as move_ins,
        avg(units)                        as avg_units
    from {{ ref('mart_portfolio_month') }}
    group by all
),

same_property as (
    select
        cur.year,
        sum(cur.net_operating_income) / sum(prev.net_operating_income) - 1 as same_property_noi_growth,
        count(*)                                                           as same_property_count
    from y cur
    join y prev on prev.property_id = cur.property_id and prev.year = cur.year - 1
    where cur.months = 12 and prev.months = 12
    group by cur.year
)

select
    y.year,
    count(*)                                                  as properties,
    sum(y.avg_units)                                          as avg_units,
    sum(y.physical_occupancy * y.avg_units) / sum(y.avg_units) as physical_occupancy,
    sum(y.gross_potential_rent)                               as gross_potential_rent,
    sum(y.loss_to_lease) / sum(y.gross_potential_rent)        as loss_to_lease_pct,
    sum(y.vacancy_loss) / sum(y.gross_potential_rent)         as vacancy_loss_pct,
    sum(y.bad_debt) / sum(y.effective_gross_income + y.bad_debt) as bad_debt_pct,
    sum(y.effective_gross_income)                             as effective_gross_income,
    sum(y.operating_expenses)                                 as operating_expenses,
    sum(y.net_operating_income)                               as net_operating_income,
    sum(y.net_operating_income) / sum(y.effective_gross_income) as noi_margin,
    sum(y.move_ins) / sum(y.avg_units)                        as turnover_rate,
    sp.same_property_noi_growth,
    sp.same_property_count
from y
left join same_property sp using (year)
group by y.year, sp.same_property_noi_growth, sp.same_property_count
order by y.year
