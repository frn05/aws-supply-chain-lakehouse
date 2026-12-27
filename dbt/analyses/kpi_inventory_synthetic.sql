-- SINTÉTICO: Stockout Rate, Inventory Turnover (período) e Inventory Coverage (dias).
with daily as (
    select
        snapshot_date,
        sum(inventory_value) as inventory_value,
        sum(issued_cost) as issued_cost,
        sum(case when is_stockout then 1 else 0 end) as stockout_rows,
        count(*) as total_rows
    from {{ ref('fct_inventory_daily') }}
    group by snapshot_date
)

select
    date_trunc('month', snapshot_date) as snapshot_month,
    cast(sum(stockout_rows) as double) / sum(total_rows) as stockout_rate,
    cast(sum(issued_cost) as double) / nullif(avg(cast(inventory_value as double)), 0)
        as inventory_turnover,
    avg(cast(inventory_value as double)) / nullif(avg(cast(issued_cost as double)), 0)
        as inventory_coverage_days
from daily
group by 1
order by 1
