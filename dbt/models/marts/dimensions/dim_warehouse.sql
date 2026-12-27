select
    d.warehouse_id,
    d.warehouse_name,
    d.city,
    d.state,
    d.is_synthetic,
    s.region
from {{ ref('stg_warehouses') }} as d
left join {{ ref('brazil_states') }} as s on d.state = s.state_code
