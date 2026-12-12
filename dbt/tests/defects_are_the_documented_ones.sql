-- The checks find exactly the defects documented in seeds/expected_export_defects.csv.
-- A new kind of defect, or a different count, fails the build until someone looks.
select coalesce(f.source, e.source) as source, coalesce(f.defect, e.defect) as defect,
       f.rows_affected as found, e.expected_rows as expected
from {{ ref('mart_data_quality') }} f
full outer join {{ ref('expected_export_defects') }} e using (source, defect)
where f.rows_affected is distinct from e.expected_rows
