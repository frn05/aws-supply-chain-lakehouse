select
    {{ to_date('snapshot_date') }} as snapshot_date,
    {{ to_text('warehouse_id') }} as warehouse_id,
    {{ to_text('product_id') }} as product_id,
    {{ to_text('product_source') }} as product_source,
    {{ to_int('opening_quantity') }} as opening_quantity,
    {{ to_int('received_quantity') }} as received_quantity,
    {{ to_int('issued_quantity') }} as issued_quantity,
    {{ to_int('adjusted_quantity') }} as adjusted_quantity,
    {{ to_int('closing_quantity') }} as closing_quantity,
    {{ to_int('demand_quantity') }} as demand_quantity,
    {{ to_int('unmet_demand_quantity') }} as unmet_demand_quantity,
    {{ to_bool('is_stockout') }} as is_stockout,
    {{ to_number('unit_cost', 12, 2) }} as unit_cost,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'inventory', ['snapshot_date', 'warehouse_id', 'product_id']) }} as source_rows
