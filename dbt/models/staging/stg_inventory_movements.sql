select
    {{ to_text('movement_id') }} as movement_id,
    {{ to_date('movement_date') }} as movement_date,
    {{ to_text('warehouse_id') }} as warehouse_id,
    {{ to_text('product_id') }} as product_id,
    {{ to_text('product_source') }} as product_source,
    {{ to_text('movement_type') }} as movement_type,
    {{ to_int('quantity') }} as quantity,
    {{ to_text('reference_id') }} as reference_id,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'inventory_movements', ['movement_id']) }} as source_rows
