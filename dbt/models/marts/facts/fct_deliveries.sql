select
    d.order_id,
    d.customer_id,
    d.purchase_date,
    d.delivered_date,
    d.estimated_delivery_date,
    d.delivery_lead_time_days,
    d.delay_days,
    d.is_on_time,
    o.freight_amount
from {{ ref('int_order_deliveries') }} as d
inner join {{ ref('fct_orders') }} as o on d.order_id = o.order_id
