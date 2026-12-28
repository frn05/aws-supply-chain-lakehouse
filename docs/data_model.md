# Modelo de dados

## Camadas dbt

- `staging/`: um modelo por fonte, tipagem e deduplicação (Iceberg, Silver).
- `intermediate/`: regras de negócio (views).
- `marts/`: dimensões e fatos (Iceberg, Gold).

`stock_replenishment` e `geolocation` existem como sources, ainda sem modelo.

## Dimensões

| Tabela | Chave | Origem |
|---|---|---|
| `dim_date` | `date_day` | calendário 2016 a 2019 |
| `dim_product` | `product_id` | Olist + produtos apenas sintéticos |
| `dim_customer` | `customer_id` | Olist |
| `dim_seller` | `seller_id` | Olist |
| `dim_supplier` | `supplier_id` | sintética |
| `dim_warehouse` | `warehouse_id` | sintética |

As chaves são naturais. Surrogate keys e junção temporal com snapshots ficam no roadmap.

## Fatos

| Tabela | Grão | Chave | Dados |
|---|---|---|---|
| `fct_orders` | pedido | `order_id` | reais |
| `fct_deliveries` | pedido entregue | `order_id` | reais |
| `fct_purchases` | item de pedido de compra | `purchase_order_id`, `po_item_id` | sintéticos |
| `fct_inventory_movements` | movimento | `movement_id` | sintéticos |
| `fct_inventory_daily` | dia × armazém × produto | composta | sintéticos |

`fct_inventory_daily` foi acrescentada porque ruptura, giro e cobertura precisam de saldo diário.

```mermaid
erDiagram
    dim_customer ||--o{ fct_orders : customer_id
    fct_orders ||--o| fct_deliveries : order_id
    dim_supplier ||--o{ fct_purchases : supplier_id
    dim_warehouse ||--o{ fct_purchases : warehouse_id
    dim_product ||--o{ fct_purchases : product_id
    dim_product ||--o{ fct_inventory_movements : product_id
    dim_warehouse ||--o{ fct_inventory_movements : warehouse_id
    dim_product ||--o{ fct_inventory_daily : product_id
    dim_date ||--o{ fct_inventory_daily : snapshot_date
```

`dim_seller` se relaciona com os itens (`int_order_items_enriched`); um fato de itens de
venda é uma evolução planejada.

## Indicadores

| Indicador | Definição | Dados | SQL |
|---|---|---|---|
| On-time Delivery Rate | entregues até a data estimada / entregues | Real | [kpi_delivery_real](../dbt/analyses/kpi_delivery_real.sql) |
| Average Delivery Lead Time | média de dias da compra à entrega | Real | idem |
| Average Freight Cost | média do frete por pedido entregue | Real | idem |
| Supplier Delivery Performance | itens vencidos completos e no prazo / itens vencidos; e fill rate | Simulado | [kpi_supplier](../dbt/analyses/kpi_supplier_synthetic.sql) |
| Purchase Order Cycle Time | dias do pedido ao último recebimento, por item completo | Simulado | [kpi_purchasing](../dbt/analyses/kpi_purchasing_synthetic.sql) |
| Purchase Cost Analysis | valor pedido e recebido por mês e fornecedor | Simulado | idem |
| Stockout Rate | linhas produto-armazém-dia com demanda não atendida / total | Simulado | [kpi_inventory](../dbt/analyses/kpi_inventory_synthetic.sql) |
| Inventory Turnover | custo emitido no período / estoque médio a custo (não anualizado) | Simulado | idem |
| Inventory Coverage | estoque médio a custo / custo médio diário emitido | Simulado | idem |

O estoque é valorizado pelo custo base do produto, não por custo médio ponderado das compras.

## Histórico e materializações

- `snp_products` e `snp_suppliers`: estratégia `check`. Alterações só são capturadas quando
  `dbt snapshot` (ou `build`) roda.
- `fct_inventory_daily` é uma tabela Iceberg reconstruída integralmente e particionada
  mensalmente por `snapshot_date`. O grão é produto × armazém × dia.
- `fct_inventory_movements` é uma tabela Iceberg reconstruída integralmente e particionada
  mensalmente por `movement_date`. O grão é um movimento de estoque.
- Os dois fatos não são incrementais nem usam `merge`; o gerador determina um snapshot
  completo determinístico em cada execução.
- A Bronze usa particionamento Hive por `run_id`, independente do particionamento mensal
  Iceberg dos fatos.
