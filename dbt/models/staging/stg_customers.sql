select
    {{ to_text('customer_id') }} as customer_id,
    {{ to_text('customer_unique_id') }} as customer_unique_id,
    {{ to_text('customer_zip_code_prefix') }} as zip_code_prefix,
    {{ to_text('customer_city') }} as city,
    {{ to_text('customer_state') }} as state,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'customers', ['customer_id']) }} as source_rows
