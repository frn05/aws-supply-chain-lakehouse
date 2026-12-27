{% macro date_spine_days(start_date, end_date) %}
select date_day
from unnest(
    sequence(date '{{ start_date }}', date '{{ end_date }}', interval '1' day)
) as spine (date_day)
{% endmacro %}
