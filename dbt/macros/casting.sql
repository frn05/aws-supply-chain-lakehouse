{# Conversões das colunas string da Bronze. Iceberg no Athena exige timestamp(6). #}
{% macro to_text(column) %}nullif(trim({{ column }}), ''){% endmacro %}
{% macro to_int(column) %}try_cast({{ to_text(column) }} as integer){% endmacro %}
{% macro to_number(column, precision=12, scale=2) %}try_cast({{ to_text(column) }} as decimal({{ precision }}, {{ scale }})){% endmacro %}
{% macro to_date(column) %}try_cast({{ to_text(column) }} as date){% endmacro %}
{% macro to_ts(column) %}try_cast({{ to_text(column) }} as timestamp(6)){% endmacro %}
{% macro to_bool(column) %}try_cast({{ to_text(column) }} as boolean){% endmacro %}
