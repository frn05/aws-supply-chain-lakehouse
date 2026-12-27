select
    {{ to_text('purchase_order_id') }} as purchase_order_id,
    {{ to_int('po_item_id') }} as po_item_id,
    {{ to_text('product_id') }} as product_id,
    {{ to_text('product_source') }} as product_source,
    {{ to_int('quantity_ordered') }} as quantity_ordered,
    {{ to_number('unit_cost', 12, 2) }} as unit_cost,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'purchase_order_items', ['purchase_order_id', 'po_item_id']) }} as source_rows
