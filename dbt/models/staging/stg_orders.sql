select
    {{ to_text('order_id') }} as order_id,
    {{ to_text('customer_id') }} as customer_id,
    {{ to_text('order_status') }} as order_status,
    {{ to_ts('order_purchase_timestamp') }} as purchased_at,
    {{ to_ts('order_approved_at') }} as approved_at,
    {{ to_ts('order_delivered_carrier_date') }} as delivered_carrier_at,
    {{ to_ts('order_delivered_customer_date') }} as delivered_customer_at,
    cast({{ to_ts('order_estimated_delivery_date') }} as date) as estimated_delivery_date,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'orders', ['order_id']) }} as source_rows
