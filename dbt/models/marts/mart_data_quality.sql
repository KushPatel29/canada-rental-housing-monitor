-- Gold: what the export checks found, by defect.
select source, defect, action, count(*) as rows_affected,
       min(month) as first_month, max(month) as last_month,
       string_agg(distinct property_id, ', ' order by property_id) as properties
from {{ ref('int_dq_log') }}
group by all
order by source, defect
