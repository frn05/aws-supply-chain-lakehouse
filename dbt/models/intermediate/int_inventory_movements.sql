select
    movement_id,
    movement_date,
    warehouse_id,
    product_id,
    product_source,
    movement_type,
    quantity,
    abs(quantity) as absolute_quantity,
    reference_id,
    is_synthetic,
    _ingested_at
from {{ ref('stg_inventory_movements') }}
