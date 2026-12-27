select
    {{ to_text('goods_receipt_id') }} as goods_receipt_id,
    {{ to_text('purchase_order_id') }} as purchase_order_id,
    {{ to_int('po_item_id') }} as po_item_id,
    {{ to_date('receipt_date') }} as receipt_date,
    {{ to_int('quantity_received') }} as quantity_received,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'goods_receipts', ['goods_receipt_id']) }} as source_rows
