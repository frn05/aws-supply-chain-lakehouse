# AWS Supply Chain Lakehouse

Projeto de portfólio de Engenharia de Dados que integra dados públicos de e-commerce da
Olist com dados sintéticos de cadeia de suprimentos em um lakehouse na AWS.

O projeto combina Python, Amazon S3, AWS Glue, Amazon Athena, Apache Iceberg, dbt,
AWS SAM e GitHub Actions para demonstrar ingestão, catalogação, transformação,
modelagem dimensional e validação de dados.

## Problema de negócio

Uma operação de supply chain precisa responder:

- As entregas da Olist chegam no prazo?
- Qual é o custo médio de frete?
- Como fornecedores e ordens de compra sintéticas performam?
- Onde ocorre ruptura de estoque?
- Qual é o giro e a cobertura de estoque?

Os dados da Olist fornecem pedidos, clientes, vendedores, produtos e entregas reais.
Os dados sintéticos complementam fornecedores, compras, recebimentos, estoque e
movimentações. As conclusões sintéticas demonstram técnicas analíticas e não representam
eventos reais de uma empresa.

## Arquitetura

```mermaid
flowchart LR
    O[CSVs Olist] --> I[Python: validação e Parquet]
    G[Gerador sintético] --> I
    I --> B[(S3 Bronze)]
    C[Glue Data Catalog] --- B
    B --> A[Athena Engine 3]
    D[dbt Core] --> A
    A --> S[(Silver Iceberg)]
    S --> Gd[(Gold Iceberg)]
    SF[Step Functions] --> L[Lambdas]
    EB[EventBridge] --> SF
```

O diagrama apresenta o fluxo planejado e configurado. Os componentes abaixo possuem
estado de evidência diferente:

| Componente | Estado confirmado |
|---|---|
| CloudFormation/SAM | Stack `supply-chain-dev` em `CREATE_COMPLETE`, com 34 recursos |
| S3 | Bucket criado e cargas Bronze enviadas |
| Glue | 17 tabelas Bronze registradas |
| Athena | Contagens Bronze validadas e fatos Gold consultáveis |
| dbt Athena | Dois fatos de estoque reconstruídos e 11 testes históricos aprovados |
| EventBridge | Configurado, mas desabilitado |
| Step Functions | Template e máquina de estados configurados; não há evidência de execução bem-sucedida |
| GitHub OIDC | Configurado no template/workflow; não efetivamente exercitado |
| Snapshots dbt | Recursos presentes no projeto; execução bem-sucedida não comprovada |

Decisões detalhadas em [docs/architecture.md](docs/architecture.md).

## Stack tecnológica

- Python 3.12
- Docker
- Amazon S3
- AWS Glue Data Catalog
- Amazon Athena Engine 3
- Apache Iceberg
- dbt Core 1.11.17
- dbt-athena 1.11.3
- AWS Lambda
- AWS Step Functions
- Amazon EventBridge
- AWS SAM / CloudFormation
- GitHub Actions
- GitHub OIDC para AWS

## Status do projeto

| Status | Evidência |
|---|---|
| Implementado e testado localmente | Gerador sintético, contratos CSV, conversão Bronze, validadores, Lambdas com fakes de S3 e testes unitários |
| Validado estaticamente | Template SAM, máquina de estados, workflows, projeto dbt e links internos |
| Implantado na AWS | Stack `supply-chain-dev` em `CREATE_COMPLETE`, com 34 recursos, bucket criado e cargas Bronze enviadas |
| Executado contra Athena | 1.730.905 registros Bronze validados nas 17 tabelas; fatos Gold materializados e consultáveis |
| Validado por dbt no Athena | 11 testes dos dois fatos de estoque aprovados em execução histórica |
| Pendente ou não comprovado | Dashboard de BI, testes completos de integração AWS, alarmes, execução bem-sucedida da Step Functions e exercício efetivo do OIDC |

Esta classificação não afirma que todos os componentes AWS foram implantados ou testados.

## Fontes de dados

- **Olist:** dados públicos de e-commerce distribuídos sob licença CC BY-NC-SA 4.0.
  Os CSVs não são publicados neste repositório. Consulte
  [docs/data_sources.md](docs/data_sources.md).
- **Sintéticos:** fornecedores, ordens de compra, recebimentos, inventário e movimentações.
  Configurados com seed `42`, período de `2017-01-01` a `2018-08-31` e campo
  `is_synthetic`.

## Fluxo de dados

1. Os CSVs são validados por contratos centralizados.
2. Cada carga recebe um `run_id` UTC.
3. O pipeline gera o CSV original, arquivos Parquet e um manifesto.
4. O upload envia os objetos para os prefixos Bronze no S3.
5. As Lambdas localizam e validam o manifesto e registram o histórico.
6. O dbt lê as fontes Bronze pelo Glue Data Catalog.
7. O staging cria tabelas tipadas e deduplicadas na Silver.
8. Os marts criam dimensões e fatos Iceberg na Gold.

## Camadas de dados

| Camada | Localização | Conteúdo |
|---|---|---|
| Bronze | S3 `bronze/files/` e `bronze/tables/` | Arquivos originais e Parquet externos; partição Hive por `run_id` |
| Silver | S3 `warehouse/`, schema `supply_chain_dev_silver` | Tabelas Iceberg tipadas e deduplicadas |
| Gold | S3 `warehouse/`, schema `supply_chain_dev_gold` | Dimensões e fatos Iceberg |
| Snapshots | Schema `supply_chain_dev_snapshots` | Histórico SCD Type 2 configurado para produtos e fornecedores |

Os prefixos físicos e os nomes dos schemas podem variar por variáveis de ambiente.

## Modelagem dbt

O projeto é organizado em staging, intermediate e marts.

- Dimensões: data, produto, cliente, vendedor, fornecedor e armazém.
- Fatos: pedidos, entregas, compras, movimentos de estoque e inventário diário.
- `fct_inventory_daily` é uma tabela reconstruída integralmente e particionada
  mensalmente por `snapshot_date`.
- `fct_inventory_movements` é uma tabela reconstruída integralmente e particionada
  mensalmente por `movement_date`.
- `snp_products` e `snp_suppliers` são snapshots configurados por estratégia `check`.

Os fatos de estoque não são incrementais nem usam `merge`. A reconstrução integral é
adequada ao gerador determinístico que cria uma carga completa a cada execução.

Detalhes em [docs/data_model.md](docs/data_model.md).

## Orquestração AWS

O template SAM declara S3, Glue, Athena, Lambdas, Step Functions, EventBridge, log groups
e roles IAM. A CloudFormation foi implantada historicamente com a stack
`supply-chain-dev`.

O EventBridge permanece desabilitado. As Lambdas e a Step Functions estão configuradas,
mas este repositório não apresenta evidência de uma execução bem-sucedida da Step Functions.

O GitHub OIDC está definido no template e no workflow, mas não foi efetivamente exercitado.
As credenciais AWS devem continuar temporárias e não devem ser versionadas.

O plano operacional está em [docs/aws_deployment.md](docs/aws_deployment.md).

## Testes e validações

- Testes unitários para gerador, contratos, pipeline, validadores e Lambdas.
- Validação local de SQL com DuckDB.
- dbt generic tests e custom tests.
- `dbt parse` valida o projeto sem executar consultas.
- `dbt compile` compila o projeto sem executar os modelos.
- Testes de integração AWS estão pendentes.

Os arquivos `manifest.json` e `run_results.json` representam recursos encontrados e
execuções registradas separadamente. A presença de uma data test no manifest não comprova
uma execução bem-sucedida.

## Evidências do projeto

As imagens abaixo são capturas reais armazenadas neste repositório.

### AWS

| Evidência | Captura | O que comprova |
|---|---|---|
| Bucket e prefixos principais | [aws-s3-bucket.png](docs/images/aws-s3-bucket.png) | Estrutura do bucket S3 e prefixos `athena-results`, `bronze`, `warehouse` e `backups` |
| Layout de dados no warehouse | [aws-s3-warehouse.png](docs/images/aws-s3-warehouse.png) | Organização física das tabelas Iceberg dentro de `warehouse/` |
| Tabelas Gold no Glue | [aws-glue-gold-tables.png](docs/images/aws-glue-gold-tables.png) | Organização das dimensões e fatos no database Gold |
| Contagens dos fatos no Athena | [aws-athena-gold-validation.png](docs/images/aws-athena-gold-validation.png) | Consulta e contagens históricas de `fct_inventory_daily` e `fct_inventory_movements` |
| Definição da máquina de estados | [aws-step-functions-execution.png](docs/images/aws-step-functions-execution.png) | Estado da definição implantada da máquina; a imagem não mostra uma execução bem-sucedida |

### dbt

| Evidência | Captura | O que comprova |
|---|---|---|
| Sources | [dbt-sources.png](docs/images/dbt-sources.png) | Interface de documentação dos sources Olist |
| Linhagem geral | [dbt-lineage-overview.png](docs/images/dbt-lineage-overview.png) | Relações de models, sources e dependências observadas no dbt |
| Linhagem do inventário diário | [dbt-lineage-inventory-daily.png](docs/images/dbt-lineage-inventory-daily.png) | Dependência de `synthetic.inventory` até `stg_inventory`, `fct_inventory_daily` e KPI |

Nenhuma imagem deve ser usada para inferir credenciais, IDs de conta, tokens ou recursos
não visíveis na captura.

## Resultados históricos confirmados

Os seguintes resultados são históricos e não representam uma nova execução no momento
da leitura deste README:

- Stack CloudFormation `supply-chain-dev`: `CREATE_COMPLETE`.
- 34 recursos na stack.
- Bucket S3 criado e cargas Bronze enviadas.
- 17 tabelas Bronze registradas no Glue.
- 1.730.905 registros Bronze validados no Athena nas 17 tabelas.
- Fatos Gold materializados e consultáveis no Athena.
- `fct_inventory_daily`: 91.200 registros.
- `fct_inventory_movements`: 76.337 registros.
- Os dois fatos foram reconstruídos como tabelas Iceberg com particionamento mensal.
- 11 testes dbt dos dois fatos aprovados em execução histórica.
- Zero duplicidades nas chaves compostas verificadas.
- Período dos fatos sintéticos: `2017-01-01` a `2018-08-31`.

Historicamente, o manifesto dbt registrou 30 modelos, 98 data tests declarados,
17 sources e 2 snapshots. Esses números representam recursos declarados no manifesto e
não significam que todos os testes ou snapshots foram executados com sucesso.

## Segurança

- Bucket privado com bloqueio de acesso público.
- SSE-S3 e transporte HTTPS obrigatório.
- OIDC restrito ao repositório e ao environment GitHub no template.
- Lambdas com permissões específicas para os prefixos necessários.
- Access Keys e secrets não devem ser versionados.

O exercício efetivo do GitHub OIDC não está comprovado.

## Custos

Os recursos potencialmente cobrados incluem S3, Athena, Glue, Lambda, Step Functions,
CloudWatch Logs e GitHub Actions.

Consulte [docs/cost_analysis.md](docs/cost_analysis.md) antes de executar deploy ou
consultas AWS. O limite de bytes por consulta é uma proteção técnica e não um limite
mensal garantido.

## Execução local

Pré-requisitos:

- Docker Desktop ou Docker Engine.
- GNU Make no Linux, macOS ou WSL.
- Python 3.12 para execução sem Docker.

```bash
make build
make test
make synthetic
make ingest-synthetic
make check
```

Para baixar e processar a Olist:

```bash
make ingest-olist
```

Sem Docker:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r docker/requirements.txt
pytest
dbt deps --project-dir dbt
dbt parse --project-dir dbt
```

## Execução na AWS

Não execute deploy ou consultas AWS sem revisar custos e credenciais.

1. Configure AWS SSO ou um perfil local temporário.
2. Revise o template SAM.
3. Implante manualmente e mantenha `ScheduleState=DISABLED`.
4. Configure `.env` com os valores de bucket e workgroup necessários.
5. Faça upload das cargas Bronze.
6. Execute a máquina de estados somente quando a conta estiver pronta.
7. Execute o dbt apenas após a validação dos recursos AWS.

Os detalhes estão em [docs/aws_deployment.md](docs/aws_deployment.md).

## Limitações conhecidas

- O registro de partições Bronze é manual.
- Os testes de integração AWS não estão implementados.
- A validação DuckDB não prova compatibilidade Athena/Iceberg.
- Os dados sintéticos não representam demanda real da Olist.
- O manifesto não comprova a execução dos 98 testes declarados.
- Não há evidência de execução bem-sucedida da Step Functions.
- Não há evidência de GitHub OIDC efetivamente exercitado.
- Não há evidência de todos os snapshots dbt executados com sucesso.
- Dashboard de BI não está implementado.

## Estrutura do repositório

```text
data/
  raw/
  synthetic/
  processed/
dbt/
  models/
  snapshots/
  seeds/
  analyses/
  tests/
docker/
docs/
infra/
ingestion/
orchestration/
scripts/
tests/
.github/workflows/
```

## Licença

Código sob [MIT](LICENSE). Dados da Olist seguem a licença CC BY-NC-SA 4.0 e não são
publicados neste repositório.
