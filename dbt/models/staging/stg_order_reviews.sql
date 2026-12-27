select
    {{ to_text('review_id') }} as review_id,
    {{ to_text('order_id') }} as order_id,
    {{ to_int('review_score') }} as review_score,
    {{ to_text('review_comment_title') }} as comment_title,
    {{ to_text('review_comment_message') }} as comment_message,
    {{ to_ts('review_creation_date') }} as created_at,
    {{ to_ts('review_answer_timestamp') }} as answered_at,
    _run_id,
    {{ to_ts('_ingested_at') }} as _ingested_at
from {{ latest_snapshot('olist', 'order_reviews', ['review_id', 'order_id']) }} as source_rows
