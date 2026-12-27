select
    {{ to_text('p.product_id') }} as product_id,
    {{ to_text('p.product_category_name') }} as category_name,
    {{ to_text('t.product_category_name_english') }} as category_name_english,
    {{ to_int('p.product_weight_g') }} as weight_g,
    {{ to_int('p.product_length_cm') }} as length_cm,
    {{ to_int('p.product_height_cm') }} as height_cm,
    {{ to_int('p.product_width_cm') }} as width_cm,
    p._run_id,
    {{ to_ts('p._ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'products', ['product_id']) }} as p
left join {{ latest_snapshot('olist', 'product_category_translation', ['product_category_name']) }} as t
    on p.product_category_name = t.product_category_name
