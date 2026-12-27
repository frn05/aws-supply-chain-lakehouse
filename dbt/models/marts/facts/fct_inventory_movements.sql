{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key='movement_id',
        partitioned_by=['month(movement_date)'],
        on_schema_change='fail'
    )
}}

-- Grão: um movimento de estoque (SINTÉTICO).
-- O merge não remove linhas que sumiram da origem: use --full-refresh ao mudar o gerador.
select
    movement_id,
    movement_date,
    warehouse_id,
    product_id,
    movement_type,
    quantity,
    absolute_quantity,
    reference_id,
    is_synthetic,
    _ingested_at
from {{ ref('int_inventory_movements') }}
{% if is_incremental() %}
where _ingested_at > (select max(_ingested_at) from {{ this }})
{% endif %}
