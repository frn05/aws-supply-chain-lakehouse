select
    d.seller_id,
    d.zip_code_prefix,
    d.city,
    d.state,
    s.region
from {{ ref('stg_sellers') }} as d
left join {{ ref('brazil_states') }} as s on d.state = s.state_code
