-- No rent-roll row disappears without a reason: kept rows + dropped rows = exported rows.
with exported as (select count(*) as n from {{ ref('stg_rent_roll') }}),
kept as (select count(*) as n from {{ ref('int_rent_roll_checked') }}),
dropped as (select count(*) as n from {{ ref('int_dq_log') }} where source = 'rent_roll' and action = 'dropped')
select exported.n as exported, kept.n as kept, dropped.n as dropped
from exported, kept, dropped
where exported.n <> kept.n + dropped.n
