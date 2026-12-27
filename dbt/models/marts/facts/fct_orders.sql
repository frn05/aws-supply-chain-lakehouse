-- Grão: um pedido. Agrega cada tabela filha antes do join para não multiplicar valores.
with items as (
    select
        order_id,
        count(*) as item_count,
        sum(price) as items_amount,
        sum(freight_value) as freight_amount
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments as (
    select order_id, sum(payment_value) as payment_amount
    from {{ ref('stg_order_payments') }}
    group by order_id
),

reviews as (
    select order_id, avg(cast(review_score as double)) as average_review_score
    from {{ ref('stg_order_reviews') }}
    group by order_id
)

select
    o.order_id,
    o.customer_id,
    o.order_status,
    cast(o.purchased_at as date) as purchase_date,
    coalesce(i.item_count, 0) as item_count,
    i.items_amount,
    i.freight_amount,
    p.payment_amount,
    r.average_review_score
from {{ ref('stg_orders') }} as o
left join items as i on o.order_id = i.order_id
left join payments as p on o.order_id = p.order_id
left join reviews as r on o.order_id = r.order_id
