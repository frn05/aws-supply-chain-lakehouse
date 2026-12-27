select
    {{ to_text('supplier_id') }} as supplier_id,
    {{ to_text('supplier_name') }} as supplier_name,
    {{ to_text('supplier_state') }} as state,
    {{ to_int('lead_time_days') }} as lead_time_days,
    {{ to_number('reliability_score', 4, 2) }} as reliability_score,
    {{ to_bool('is_synthetic') }} as is_synthetic,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('synthetic', 'suppliers', ['supplier_id']) }} as source_rows
