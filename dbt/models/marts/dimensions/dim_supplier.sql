select
    supplier_id,
    supplier_name,
    state,
    lead_time_days,
    reliability_score,
    is_synthetic
from {{ ref('stg_suppliers') }}
