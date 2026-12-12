-- The rent roll and the tenant ledger come from different exports. For every property and
-- month, the contract rent of occupied units must equal the rent charged, to the cent.
select property_id, month, in_place_rent, rent_charged
from {{ ref('mart_portfolio_month') }}
where abs(in_place_rent - rent_charged) > 0.005
