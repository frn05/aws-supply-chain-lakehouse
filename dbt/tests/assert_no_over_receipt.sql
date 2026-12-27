select *
from {{ ref('int_purchase_order_receipts') }}
where quantity_received > quantity_ordered
