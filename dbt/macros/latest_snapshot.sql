{#
  Linhas da execução de ingestão mais recente, sem duplicatas pela chave.
  A Bronze preserva o histórico; a Silver representa a foto atual da fonte.
#}
{% macro latest_snapshot(source_name, table_name, key_columns) %}
(
    select *
    from (
        select
            *,
            row_number() over (
                partition by {{ key_columns | join(', ') }}
                order by _ingested_at desc
            ) as _row_number
        from {{ source(source_name, table_name) }}
        where _run_id = (select max(_run_id) from {{ source(source_name, table_name) }})
    ) as ranked
    where _row_number = 1
)
{% endmacro %}
