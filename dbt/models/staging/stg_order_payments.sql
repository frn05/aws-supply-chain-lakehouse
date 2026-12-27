select
    {{ to_text('order_id') }} as order_id,
    {{ to_int('payment_sequential') }} as payment_sequential,
    {{ to_text('payment_type') }} as payment_type,
    {{ to_int('payment_installments') }} as payment_installments,
    {{ to_number('payment_value', 12, 2) }} as payment_value,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'order_payments', ['order_id', 'payment_sequential']) }} as source_rows
