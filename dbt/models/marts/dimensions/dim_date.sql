with days as (
    {{ date_spine_days('2016-01-01', '2019-12-31') }}
)

select
    cast(date_day as date) as date_day,
    year(date_day) as year_number,
    quarter(date_day) as quarter_number,
    month(date_day) as month_number,
    day(date_day) as day_of_month,
    day_of_week(date_day) as iso_day_of_week,
    day_of_week(date_day) in (6, 7) as is_weekend
from days
