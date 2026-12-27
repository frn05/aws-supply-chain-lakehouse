-- Avalia apenas itens cujo prazo já venceu na última data observada (dados sintéticos).
with as_of as (
    select max(snapshot_date) as as_of_date from {{ ref('stg_inventory') }}
)

select
    r.supplier_id,
    count(*) as due_items,
    sum(
        case when r.is_fully_received and r.last_receipt_date <= r.expected_delivery_date
            then 1 else 0 end
    ) as on_time_in_full_items,
    sum(r.quantity_ordered) as quantity_ordered,
    sum(r.quantity_received) as quantity_received
from {{ ref('int_purchase_order_receipts') }} as r
cross join as_of as a
where r.expected_delivery_date <= a.as_of_date
group by r.supplier_id
