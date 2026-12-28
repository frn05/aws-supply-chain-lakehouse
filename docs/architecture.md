# Arquitetura

## Visão geral

```mermaid
flowchart TB
    subgraph Local["Máquina local (Docker)"]
        R[data/raw] --> V[Validação] --> P[CSV original + Parquet + manifesto]
        G[Gerador sintético] --> V
    end
    subgraph AWS
        P -->|upload| S3B[(S3 bronze/)]
        EV[EventBridge, desabilitado por padrão] --> SF[Step Functions]
        SF --> L1[discover_manifest] --> L2[validate_files] --> L3[register_ingestion]
        L3 --> H[(bronze/_history)]
        CAT[Glue Data Catalog] --- S3B
        ATH[Athena engine 3] --> CAT
        ATH --> SIL[(Silver: Iceberg)] --> GLD[(Gold: Iceberg)]
    end
    DBT[dbt Core: Docker local ou GitHub Actions via OIDC] -->|SQL| ATH
    GLD --> BI[Ferramenta de BI, planejada]
```

## Fluxo de dados

1. O CLI valida todos os CSVs; se um falhar, nada é gravado.
2. Para cada `run_id` (timestamp UTC) grava o CSV original, um Parquet com colunas `string`
   mais `_run_id`, `_ingested_at` e `_source_file`, e por último o manifesto.
3. Com `--upload`, envia ao S3 (manifesto por último).
4. A máquina de estados confere existência e tamanho dos objetos e registra o histórico. Ela
   **não** baixa dados do Kaggle e **não** executa dbt. O SHA-256 fica no manifesto para
   auditoria, mas as Lambdas não o recalculam.
5. O dbt, disparado à parte, lê a Bronze e constrói Silver e Gold.

## Responsabilidades

| Serviço | Papel |
|---|---|
| S3 | Data lake, resultados do Athena |
| Glue Data Catalog | Metadados (sem jobs Glue ETL nem crawlers) |
| Athena | Motor SQL |
| dbt | Transformação, testes, snapshots |
| Lambda | Tarefas curtas de validação e registro |
| Step Functions | Ordem e retentativas dessas tarefas |
| EventBridge | Agendamento opcional |
| SAM/CloudFormation | Infraestrutura como código |

## Zonas

| Zona | Prefixo / schema | Conteúdo |
|---|---|---|
| Bronze | `bronze/files/`, `bronze/tables/`; database `supply_chain_dev_bronze` | Arquivos originais imutáveis e tabelas externas Parquet **não** Iceberg |
| Silver | `warehouse/`; schema `supply_chain_dev_silver` | Tabelas Iceberg tipadas e deduplicadas; views intermediárias; seed |
| Gold | `warehouse/`; schema `supply_chain_dev_gold` | Dimensões e fatos Iceberg |
| Histórico | schema `supply_chain_dev_snapshots` | Snapshots SCD Type 2 |

Os arquivos em `bronze/` são geridos pela ingestão. Os de `warehouse/` são geridos pelo
Iceberg e pelo dbt-athena: **não apague nem edite manualmente**.

## dbt e Athena

- Iceberg requer Athena engine 3; o workgroup fixa essa versão.
- Os fatos de estoque são modelos `table`, não incrementais.
- As tabelas são reconstruídas integralmente em cada execução porque o gerador determina um
  snapshot completo e reproduz a carga completa.
- `fct_inventory_daily` é particionado mensalmente por `month(snapshot_date)`.
- `fct_inventory_movements` é particionado mensalmente por `month(movement_date)`.
- A Bronze usa particionamento Hive por `run_id`; as tabelas são Parquet externas, não Iceberg.
- Incrementais Iceberg aceitam `append`, `merge` ou `microbatch`, não `insert_overwrite`
  ([configurações do adaptador](https://docs.getdbt.com/reference/resource-configs/athena-configs)).
- Não use `--full-refresh` como estratégia necessária para esses dois fatos: a própria
  materialização `table` recria o resultado completo.
- Há limite de 100 partições por escrita no Athena; o período atual tem 20 meses.
- Timestamps são convertidos para `timestamp(6)`.
- `s3_data_naming: schema_table_unique` dá a cada recriação um local próprio.

## Segurança

- Bucket privado, SSE-S3, TLS obrigatório, versionamento e `Retain`.
- Cada Lambda só acessa o prefixo e a ação de que precisa.
- GitHub OIDC com `sub` restrito ao repositório e ao environment; sem Access Keys.
- A policy da role do dbt ainda não foi exercitada: pode faltar ou sobrar permissão.

## Decisões

| Decisão | Motivo | Custo da escolha |
|---|---|---|
| Converter CSV para Parquet antes do Athena | Reviews têm quebras de linha dentro de campos, que o leitor CSV do Athena não trata bem | Duas cópias na Bronze |
| Bronze toda em `string` | Tipagem e regras ficam versionadas no dbt | Conversão na Silver |
| Silver usa só o `run_id` mais recente | Cada carga é uma foto completa da fonte | Cargas parciais/delta exigiriam outra lógica; a consulta lê todo o histórico |
| Contratos em um único módulo | Evita divergência entre validador, Glue e dbt | Rodar o gerador ao mudar colunas |
| Sem Spark, EMR, MWAA, Redshift ou EC2 | Volume pequeno e custo | Sem processamento distribuído próprio |
| dbt fora de Lambda, sem integração com Step Functions | Separação simples e honesta | `dbt build` é manual ou via Actions |

## Pendências a validar na AWS

- Leitura recursiva das subpastas `run_id=` pelas tabelas externas.
- Views sobre colunas `timestamp(6)`, snapshots Iceberg e materializações `table`.
- Execução da Step Functions e das Lambdas.
- Reconstrução e contagem dos fatos Gold.
- Permissões IAM mínimas reais.
