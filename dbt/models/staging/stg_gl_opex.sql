select month, property_id, gl_category, cast(amount as double) as amount
from {{ synthetic('gl_opex') }}
