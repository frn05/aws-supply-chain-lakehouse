select *
from {{ ref('int_purchase_order_receipts') }}
where first_receipt_date <= order_date
