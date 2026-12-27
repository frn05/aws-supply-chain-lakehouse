-- Grão: um item de pedido de compra (dados sintéticos).
with receipts as (
    select
        purchase_order_id,
        po_item_id,
        sum(quantity_received) as quantity_received,
        min(receipt_date) as first_receipt_date,
        max(receipt_date) as last_receipt_date
    from {{ ref('stg_goods_receipts') }}
    group by purchase_order_id, po_item_id
)

select
    i.purchase_order_id,
    i.po_item_id,
    o.supplier_id,
    o.warehouse_id,
    i.product_id,
    i.product_source,
    o.order_date,
    o.expected_delivery_date,
    i.quantity_ordered,
    coalesce(r.quantity_received, 0) as quantity_received,
    i.unit_cost,
    r.first_receipt_date,
    r.last_receipt_date,
    coalesce(r.quantity_received, 0) >= i.quantity_ordered as is_fully_received
from {{ ref('stg_purchase_order_items') }} as i
inner join {{ ref('stg_purchase_orders') }} as o
    on i.purchase_order_id = o.purchase_order_id
left join receipts as r
    on i.purchase_order_id = r.purchase_order_id and i.po_item_id = r.po_item_id
