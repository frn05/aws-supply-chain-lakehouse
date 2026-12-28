{{
    config(
        materialized='table',
        partitioned_by=['month(movement_date)']
    )
}}

-- Grão: um movimento de estoque (SINTÉTICO).
-- Histórico completo de movimentações da execução mais recente.
-- A tabela é reconstruída integralmente a cada execução.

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
