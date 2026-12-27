-- Produtos da Olist mais produtos que só existem nos dados sintéticos.
select
    product_id,
    category_name,
    category_name_english,
    weight_g,
    'olist' as product_source
from {{ ref('stg_products') }}

union all

select distinct
    product_id,
    cast(null as varchar) as category_name,
    cast(null as varchar) as category_name_english,
    cast(null as integer) as weight_g,
    'synthetic' as product_source
from {{ ref('stg_inventory') }}
where product_source = 'synthetic'
