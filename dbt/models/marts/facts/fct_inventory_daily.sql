{{
    config(
        materialized='table',
        partitioned_by=['month(snapshot_date)']
    )
}}

-- Grão: produto x armazém x dia (SINTÉTICO).
-- Snapshot completo do estoque para análise de ruptura, giro e cobertura.
-- A tabela é reconstruída integralmente a cada execução.

select
    snapshot_date,
    warehouse_id,
    product_id,
    opening_quantity,
    closing_quantity,
    issued_quantity,
    demand_quantity,
    unmet_demand_quantity,
    is_stockout,
    closing_quantity * unit_cost as inventory_value,
    issued_quantity * unit_cost as issued_cost,
    is_synthetic,
    _ingested_at
from {{ ref('stg_inventory') }}
