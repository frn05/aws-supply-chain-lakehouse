select
    {{ to_text('purchase_order_id') }} as purchase_order_id,
    {{ to_text('supplier_id') }} as supplier_id,
    {{ to_text('warehouse_id') }} as warehouse_id,
    {{ to_date('order_date') }} as order_date,
    {{ to_date('expected_delivery_date') }} as expected_delivery_date,
    {{ to_text('order_status') }} as order_status,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'purchase_orders', ['purchase_order_id']) }} as source_rows
