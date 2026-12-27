-- SINTÉTICO: Purchase Order Cycle Time e Purchase Cost Analysis.
select
    date_trunc('month', order_date) as order_month,
    supplier_id,
    avg(cycle_time_days) as average_item_cycle_time_days,
    sum(ordered_amount) as ordered_amount,
    sum(received_amount) as received_amount
from {{ ref('fct_purchases') }}
group by 1, 2
order by 1, 2
