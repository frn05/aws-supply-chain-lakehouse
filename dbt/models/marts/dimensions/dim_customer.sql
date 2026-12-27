select
    d.customer_id,
    d.customer_unique_id,
    d.zip_code_prefix,
    d.city,
    d.state,
    s.region
from {{ ref('stg_customers') }} as d
left join {{ ref('brazil_states') }} as s on d.state = s.state_code
