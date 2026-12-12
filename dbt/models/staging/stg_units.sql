select unit_id, property_id, unit_type, cast(sq_ft as integer) as sq_ft
from {{ synthetic('units') }}
