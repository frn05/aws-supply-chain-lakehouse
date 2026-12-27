-- Grão: um item de pedido de compra (SINTÉTICO).
select
    purchase_order_id,
    po_item_id,
    supplier_id,
    warehouse_id,
    product_id,
    order_date,
    expected_delivery_date,
    first_receipt_date,
    last_receipt_date,
    quantity_ordered,
    quantity_received,
    unit_cost,
    quantity_ordered * unit_cost as ordered_amount,
    quantity_received * unit_cost as received_amount,
    is_fully_received,
    case when is_fully_received
        then date_diff('day', order_date, last_receipt_date)
    end as cycle_time_days,
    true as is_synthetic
from {{ ref('int_purchase_order_receipts') }}
