# Fontes de dados

## Olist (dados reais)

*Brazilian E-Commerce Public Dataset by Olist*: cerca de 100 mil pedidos de 2016 a 2018.
Fonte: <https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>.
Licença [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): atribuição,
uso não comercial e compartilhamento de derivados pela mesma licença. Não publique os dados,
nem extratos deles, no repositório.

### Download

1. Entre no Kaggle, abra a página acima e baixe o ZIP.
2. Extraia os nove CSVs diretamente em `data/raw/olist/`, sem subpastas.
3. Execute `make ingest-olist`.

| Arquivo | Grão | Uso |
|---|---|---|
| `olist_orders_dataset.csv` | pedido | modelado |
| `olist_customers_dataset.csv` | `customer_id` | modelado |
| `olist_order_items_dataset.csv` | item | modelado |
| `olist_order_payments_dataset.csv` | parcela de pagamento (`payment_sequential`) | modelado |
| `olist_order_reviews_dataset.csv` | `review_id` + `order_id` | modelado |
| `olist_products_dataset.csv` | produto | modelado |
| `olist_sellers_dataset.csv` | vendedor | modelado |
| `product_category_name_translation.csv` | categoria | modelado |
| `olist_geolocation_dataset.csv` | ponto por prefixo de CEP (há repetições) | só Bronze |

### Relacionamentos

`orders.customer_id → customers`; `order_items.order_id → orders`;
`order_items.product_id → products`; `order_items.seller_id → sellers`;
`order_payments.order_id` e `order_reviews.order_id → orders`.
`customer_unique_id` identifica a pessoa; `customer_id` muda a cada pedido.

As colunas `product_name_lenght` e `product_description_lenght` têm essa grafia na origem.

> Os contratos em `ingestion/sources/contracts.py` ainda não foram testados contra os
> arquivos oficiais, que não estavam disponíveis na criação do projeto. Se o validador acusar
> diferença de cabeçalho, ajuste o contrato e rode `make generate-schemas`.

## Dados sintéticos (não são da Olist)

`make synthetic` grava oito CSVs em `data/synthetic/` e um `generation_summary.json`.
Padrões: seed 42, 2017-01-01 a 2018-08-31, 50 produtos, 10 fornecedores, 3 armazéns.
Mesma seed, mesmos parâmetros e mesma lista de produtos produzem a mesma saída.

Se `olist_products_dataset.csv` existir, os `product_id` são amostrados dele
(`product_source = olist`). Caso contrário, são `SYN-PRD-*`. Todo o restante é inventado.

### Regras

- Fornecedor: lead time de 3 a 21 dias e confiabilidade de 0,65 a 0,98.
- Cada produto tem um fornecedor e um custo base de 5 a 250.
- Demanda diária por produto e armazém em torno de uma média fixa; a não atendida marca ruptura.
- Reposição quando saldo + pedidos em aberto ≤ demanda média × (lead time + 3).
- Quantidade pedida: cerca de 30 dias de demanda, mínimo 10.
- Atraso de 1 a 10 dias com probabilidade `1 - confiabilidade`; 10% chegam em duas remessas.
- Recebimentos posteriores ao fim do período não existem, e o pedido fica em aberto.
- Ajustes de inventário raros e sempre negativos.
- `saldo final = abertura + recebido - emitido + ajustes`; no primeiro dia a abertura é o
  saldo inicial, registrado como movimento `INITIAL_BALANCE`.

### Limitações

A demanda simulada **não deriva das vendas da Olist**, e custos não têm relação com preços.
Não há sazonalidade, cancelamento de compra, devolução nem transferência entre armazéns.
Conclusões sobre fornecedores e estoque demonstram a técnica, não o negócio real.
