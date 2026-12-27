-- REAL (Olist): On-time Delivery Rate, Average Delivery Lead Time e Average Freight Cost.
select
    date_trunc('month', purchase_date) as purchase_month,
    avg(case when is_on_time then 1.0 else 0.0 end) as on_time_delivery_rate,
    avg(delivery_lead_time_days) as average_delivery_lead_time_days,
    avg(freight_amount) as average_freight_cost_per_delivered_order
from {{ ref('fct_deliveries') }}
group by 1
order by 1
