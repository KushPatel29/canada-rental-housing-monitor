select u.*, p.cma_code, p.rent_controlled from {{ ref('stg_units') }} u join {{ ref('stg_properties') }} p using (property_id)
