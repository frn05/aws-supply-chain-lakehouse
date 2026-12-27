-- Grão: um pedido entregue (dados reais da Olist).
select
    order_id,
    customer_id,
    cast(purchased_at as date) as purchase_date,
    cast(delivered_customer_at as date) as delivered_date,
    estimated_delivery_date,
    date_diff('day', cast(purchased_at as date), cast(delivered_customer_at as date))
        as delivery_lead_time_days,
    date_diff('day', estimated_delivery_date, cast(delivered_customer_at as date))
        as delay_days,
    cast(delivered_customer_at as date) <= estimated_delivery_date as is_on_time
from {{ ref('stg_orders') }}
where order_status = 'delivered'
    and delivered_customer_at is not null
    and estimated_delivery_date is not null
