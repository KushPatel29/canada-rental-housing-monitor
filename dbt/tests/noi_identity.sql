-- NOI = effective gross income - operating expenses, and EGI = rent + other income - bad debt.
select property_id, month
from {{ ref('mart_portfolio_month') }}
where abs(net_operating_income - (effective_gross_income - operating_expenses)) > 0.01
   or abs(effective_gross_income - (rent_charged + other_income - bad_debt)) > 0.01
