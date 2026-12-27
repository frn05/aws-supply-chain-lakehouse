select
    {{ to_text('warehouse_id') }} as warehouse_id,
    {{ to_text('warehouse_name') }} as warehouse_name,
    {{ to_text('warehouse_city') }} as city,
    {{ to_text('warehouse_state') }} as state,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'warehouses', ['warehouse_id']) }} as source_rows
