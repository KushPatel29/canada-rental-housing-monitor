-- Gold: one row per property and month, the operator lens (synthetic operator).
select
    p.property_id,
    p.property_name,
    p.municipality,
    p.cma_code,
    p.rent_controlled,
    m.month,
    m.month_start,
    m.units,
    m.occupied_units,
    m.occupied_units / m.units                                        as physical_occupancy,
    m.gross_potential_rent,
    m.loss_to_lease,
    m.vacancy_loss,
    m.in_place_rent,
    m.rent_charged,
    m.other_income,
    m.bad_debt,
    m.rent_charged + m.other_income - m.bad_debt                      as effective_gross_income,
    (m.rent_charged - m.bad_debt) / m.gross_potential_rent            as economic_occupancy,
    m.collected,
    m.arrears,
    m.aged_0_30,
    m.aged_31_60,
    m.aged_61_90,
    m.aged_over_90,
    m.move_ins,
    m.operating_expenses,
    m.rent_charged + m.other_income - m.bad_debt - m.operating_expenses as net_operating_income
from {{ ref('int_property_month') }} m
join {{ ref('stg_properties') }} p using (property_id)
order by property_id, month
