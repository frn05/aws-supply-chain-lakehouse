select
    {{ to_text('order_id') }} as order_id,
    {{ to_int('order_item_id') }} as order_item_id,
    {{ to_text('product_id') }} as product_id,
    {{ to_text('seller_id') }} as seller_id,
    {{ to_ts('shipping_limit_date') }} as shipping_limit_at,
    {{ to_number('price', 12, 2) }} as price,
    {{ to_number('freight_value', 12, 2) }} as freight_value,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'order_items', ['order_id', 'order_item_id']) }} as source_rows
