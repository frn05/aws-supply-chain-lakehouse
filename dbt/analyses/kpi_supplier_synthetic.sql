-- SINTÉTICO: Supplier Delivery Performance (no prazo e completo, por item vencido).
select
    supplier_id,
    cast(on_time_in_full_items as double) / due_items as on_time_in_full_rate,
    cast(quantity_received as double) / quantity_ordered as quantity_fill_rate
from {{ ref('int_supplier_performance') }}
order by 1
