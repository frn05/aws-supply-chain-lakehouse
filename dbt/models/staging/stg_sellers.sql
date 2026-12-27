select
    {{ to_text('seller_id') }} as seller_id,
    {{ to_text('seller_zip_code_prefix') }} as zip_code_prefix,
    {{ to_text('seller_city') }} as city,
    {{ to_text('seller_state') }} as state,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'sellers', ['seller_id']) }} as source_rows
