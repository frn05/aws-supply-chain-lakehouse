# AWS Supply Chain Lakehouse

[![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-S3%20%7C%20Glue%20%7C%20Athena-orange?logo=amazonaws)](https://aws.amazon.com/)
[![dbt](https://img.shields.io/badge/dbt-Core%201.11-FF694B?logo=dbt)](https://www.getdbt.com/)
[![Apache Iceberg](https://img.shields.io/badge/Apache-Iceberg-4B8BBE)](https://iceberg.apache.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Projeto de portfólio de Engenharia de Dados que integra dados públicos de e-commerce da Olist e dados sintéticos de cadeia de suprimentos em uma arquitetura Lakehouse na AWS.

A solução utiliza Python para ingestão e validação, Amazon S3 para armazenamento, AWS Glue Data Catalog para catalogação, Amazon Athena para consultas e dbt para transformação e modelagem dimensional com Apache Iceberg.

O projeto também contempla infraestrutura como código com AWS SAM/CloudFormation e workflows de automação com GitHub Actions.

---

## Visão geral

O objetivo é demonstrar como construir uma plataforma analítica capaz de integrar diferentes fontes de dados, organizar informações em camadas e disponibilizar modelos analíticos para tomada de decisão.

### Problemas de negócio abordados

- As entregas da Olist chegam no prazo?
- Qual é o custo médio de frete?
- Como fornecedores e ordens de compra performam?
- Onde ocorrem rupturas de estoque?
- Qual é o giro e a cobertura de estoque?

Os dados públicos da Olist fornecem informações de pedidos, clientes, vendedores, produtos e entregas. Os dados sintéticos complementam o cenário com fornecedores, compras, recebimentos, inventário e movimentações de estoque.

**Importante:** os dados sintéticos demonstram técnicas de engenharia e análise de dados. Eles não representam operações reais de uma empresa.

## Arquitetura

```mermaid
flowchart LR
    O["CSVs Olist"] --> I["Python: validação e Parquet"]
    G["Gerador sintético"] --> I

    I --> B[("Amazon S3 - Bronze")]
    B --> C["AWS Glue Data Catalog"]
    B --> A["Amazon Athena Engine 3"]

    C --> A
    A --> D["dbt Core"]
    D --> S[("Silver - Iceberg")]
    S --> GD[("Gold - Iceberg")]

    SF["AWS Step Functions"] --> L["AWS Lambda"]
    EB["Amazon EventBridge"] --> SF
```

O diagrama representa a arquitetura projetada e seus componentes. A implantação e a validação efetiva de cada componente possuem estados diferentes, descritos abaixo.

### Estado dos componentes

| Componente | Situação |
|---|---|
| CloudFormation / SAM | Stack `supply-chain-dev` em `CREATE_COMPLETE`, com 34 recursos |
| Amazon S3 | Bucket criado e cargas Bronze enviadas |
| AWS Glue | 17 tabelas Bronze registradas |
| Amazon Athena | Contagens Bronze validadas e fatos Gold consultáveis |
| dbt + Athena | Dois fatos de estoque reconstruídos e 11 testes históricos aprovados |
| EventBridge | Configurado, mas desabilitado |
| Step Functions | Máquina de estados configurada; execução bem-sucedida não comprovada |
| GitHub OIDC | Configurado no template e workflow; não efetivamente exercitado |
| Snapshots dbt | Configurados para produtos e fornecedores; execução bem-sucedida não comprovada |

Detalhes da arquitetura: [docs/architecture.md](docs/architecture.md).

## Stack tecnológica

| Categoria | Tecnologias |
|---|---|
| Linguagem | Python 3.12 |
| Armazenamento | Amazon S3 |
| Catálogo | AWS Glue Data Catalog |
| Consultas SQL | Amazon Athena Engine 3 |
| Formato de tabela | Apache Iceberg |
| Transformação | dbt Core 1.11.17 |
| Adaptador | dbt-athena 1.11.3 |
| Infraestrutura | AWS SAM / CloudFormation |
| Orquestração | AWS Lambda, Step Functions e EventBridge |
| Ambiente | Docker |
| Automação | GitHub Actions |
| CI/CD | GitHub Actions com configuração OIDC para AWS |

## Status do projeto

| Etapa | Resultado |
|---|---|
| Ingestão local | Implementada e testada |
| Geração de dados sintéticos | Implementada e testada |
| Conversão para Parquet | Implementada e testada |
| Upload para S3 | Executado |
| Catalogação no Glue | Executada |
| Validação de dados no Athena | Executada |
| Modelagem dimensional | Materializada e consultável |
| Testes dbt dos fatos de estoque | 11 aprovados em execução histórica |
| Infraestrutura AWS | Stack implantada |
| Execução bem-sucedida da Step Functions | Não comprovada |
| GitHub OIDC efetivamente exercitado | Não comprovado |
| Dashboard de BI | Não implementado |

Os resultados são históricos e não representam uma nova execução no momento da leitura deste documento.

## Fontes de dados

### Olist

Dataset público de e-commerce com informações de:

- Pedidos;
- Clientes;
- Produtos;
- Vendedores;
- Pagamentos;
- Avaliações;
- Entregas;
- Geolocalização.

Os dados são distribuídos sob licença CC BY-NC-SA 4.0. Os arquivos CSV originais não são publicados neste repositório.

Mais informações: [docs/data_sources.md](docs/data_sources.md).

### Dados sintéticos

O gerador cria dados complementares de cadeia de suprimentos:

- Fornecedores;
- Armazéns;
- Ordens de compra;
- Itens de ordens de compra;
- Recebimentos;
- Inventário;
- Movimentações de estoque;
- Reposição de estoque.

Configuração histórica utilizada:

- Seed: `42`;
- Período: `2017-01-01` a `2018-08-31`;
- Identificação dos registros sintéticos por `is_synthetic`;
- Execuções identificadas por `run_id` UTC.

## Fluxo de dados

1. Os arquivos CSV são validados por contratos centralizados.
2. Cada carga recebe um identificador `run_id`.
3. O pipeline preserva os arquivos originais e gera arquivos Parquet.
4. Um manifesto registra os metadados da execução.
5. Os objetos são enviados aos prefixos Bronze no S3.
6. As Lambdas disponibilizam mecanismos de validação e registro de execução.
7. O dbt utiliza as fontes catalogadas no Glue.
8. Os modelos de staging tipam e deduplicam os dados.
9. As camadas intermediária e Gold organizam as entidades e métricas analíticas.

## Organização das camadas

| Camada | Localização | Responsabilidade |
|---|---|---|
| Bronze | `bronze/files/` e `bronze/tables/` | Preservação dos arquivos originais e dados em Parquet |
| Silver | `supply_chain_dev_silver` | Dados tipados, tratados e deduplicados em Iceberg |
| Gold | `supply_chain_dev_gold` | Dimensões e fatos para análise |
| Snapshots | `supply_chain_dev_snapshots` | Histórico SCD Type 2 configurado no dbt |

A camada Bronze utiliza organização Hive por `run_id`. As tabelas Silver e Gold utilizam Apache Iceberg.

Os prefixos físicos e schemas podem variar conforme as variáveis de ambiente.

## Modelagem analítica com dbt

A estrutura dbt é organizada em três níveis:

- **Staging:** tipagem, padronização e deduplicação das fontes.
- **Intermediate:** regras de transformação e integração.
- **Marts:** dimensões e fatos voltados à análise.

### Dimensões

- Data;
- Produto;
- Cliente;
- Vendedor;
- Fornecedor;
- Armazém.

### Fatos

- Pedidos;
- Entregas;
- Compras;
- Movimentações de estoque;
- Inventário diário.

### Modelos de inventário

| Modelo | Registros históricos | Materialização |
|---|---:|---|
| `fct_inventory_daily` | 91.200 | Tabela Iceberg |
| `fct_inventory_movements` | 76.337 | Tabela Iceberg |

Os dois fatos de estoque utilizam reconstrução integral, com particionamento mensal:

- `fct_inventory_daily`: particionamento por `snapshot_date`;
- `fct_inventory_movements`: particionamento por `movement_date`.

Não utilizam materialização incremental nem estratégia `merge`.

Os snapshots `snp_products` e `snp_suppliers` estão configurados com estratégia `check`. A execução bem-sucedida desses snapshots não está comprovada.

Detalhes: [docs/data_model.md](docs/data_model.md).

## Evidências do projeto

As imagens abaixo são capturas armazenadas no próprio repositório.

### AWS — armazenamento e catálogo

**Bucket S3 e prefixos principais**

![Bucket S3](docs/images/aws-s3-bucket.png)

**Organização física do warehouse**

![Warehouse S3](docs/images/aws-s3-warehouse.png)

**Tabelas Gold no AWS Glue**

![Glue Gold Tables](docs/images/aws-glue-gold-tables.png)

**Validação dos fatos no Athena**

![Athena Gold Validation](docs/images/aws-athena-gold-validation.png)

**Definição da máquina de estados no Step Functions**

![Step Functions](docs/images/aws-step-functions-execution.png)

A captura da Step Functions demonstra a definição/configuração apresentada, não uma execução bem-sucedida.

### dbt — documentação e linhagem

**Fontes de dados**

![dbt Sources](docs/images/dbt-sources.png)

**Linhagem geral dos modelos**

![dbt Lineage Overview](docs/images/dbt-lineage-overview.png)

**Linhagem do inventário diário**

![dbt Inventory Daily Lineage](docs/images/dbt-lineage-inventory-daily.png)

## Resultados históricos

Resultados obtidos durante as execuções e validações anteriores:

| Indicador | Resultado |
|---|---:|
| Registros Bronze | 1.730.905 |
| Tabelas Bronze no Glue | 17 |
| Fato de inventário diário | 91.200 registros |
| Fato de movimentações | 76.337 registros |
| Testes dbt dos dois fatos | 11 aprovados |
| Duplicidades nas chaves compostas verificadas | 0 |
| Período dos fatos sintéticos | 01/01/2017 a 31/08/2018 |
| Recursos na stack CloudFormation | 34 |

A stack `supply-chain-dev` foi registrada como `CREATE_COMPLETE`.

O manifesto dbt registrou historicamente 30 modelos, 98 data tests declarados, 17 sources e 2 snapshots. Esses números representam recursos declarados no projeto, não a execução bem-sucedida de todos eles.

## Testes e validações

O projeto contempla:

- Testes unitários para gerador, contratos e pipeline;
- Validação de dados;
- Testes de componentes Lambda com fakes de S3;
- Validação local de SQL com DuckDB;
- Testes genéricos e customizados do dbt;
- `dbt parse` para validação estrutural do projeto;
- `dbt compile` para compilação dos modelos.

A validação estrutural do dbt não comprova execução contra Athena.

Os testes de integração AWS completos permanecem pendentes.

Os arquivos `manifest.json` e `run_results.json` possuem finalidades diferentes: o manifesto descreve recursos do projeto, enquanto os resultados registram execuções específicas.

## Orquestração e infraestrutura AWS

A infraestrutura é declarada com AWS SAM e CloudFormation.

O template contempla:

- Amazon S3;
- AWS Glue;
- Amazon Athena;
- AWS Lambda;
- AWS Step Functions;
- Amazon EventBridge;
- CloudWatch Logs;
- Roles e permissões IAM.

A stack `supply-chain-dev` foi implantada historicamente e registrada como `CREATE_COMPLETE`, com 34 recursos.

**Restrições operacionais atuais:**

- EventBridge permanece desabilitado;
- Não há comprovação de execução bem-sucedida da Step Functions;
- GitHub OIDC não foi efetivamente exercitado;
- As credenciais devem ser temporárias e nunca versionadas;
- Não executar deploy ou consultas sem avaliar os custos.

Documentação: [docs/aws_deployment.md](docs/aws_deployment.md).

## Segurança

O projeto adota as seguintes práticas:

- Credenciais fora do código-fonte;
- Uso da cadeia de credenciais AWS disponível no ambiente;
- Configuração de bucket privado;
- Criptografia SSE-S3;
- Transporte HTTPS;
- Configuração de permissões IAM;
- Uso planejado de GitHub OIDC para autenticação em workflows.

A configuração de OIDC está presente no template e no workflow, mas seu funcionamento efetivo ainda não foi comprovado.

## Custos

Os serviços que podem gerar cobrança incluem:

- Amazon S3;
- Amazon Athena;
- AWS Glue;
- AWS Lambda;
- AWS Step Functions;
- Amazon CloudWatch Logs;
- GitHub Actions.

A arquitetura prioriza uma operação de baixo custo e mantém o EventBridge desabilitado.

O limite de bytes por consulta configurado no Athena é uma proteção por consulta, não um limite mensal garantido.

Consulte [docs/cost_analysis.md](docs/cost_analysis.md) antes de executar novas operações na AWS.

## Execução local

### Pré-requisitos

- Docker Desktop ou Docker Engine;
- Python 3.12 para execução sem Docker;
- GNU Make em Linux, macOS ou WSL.

### Construir a imagem e executar os testes

```bash
make build
make test
make synthetic
make ingest-synthetic
make check
```

### Ingestão dos dados Olist

```bash
make ingest-olist
```

Os arquivos originais da Olist devem ser obtidos separadamente, respeitando a licença de distribuição.

### Execução sem Docker

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r docker/requirements.txt
pytest
dbt deps --project-dir dbt
dbt parse --project-dir dbt
```

No Windows, adapte a ativação do ambiente virtual para:

```powershell
.venv\Scripts\Activate.ps1
```

Para executar dbt contra Athena, é necessário configurar o adaptador, as credenciais AWS e as variáveis de ambiente definidas em `dbt/profiles.yml`.

## Implantação AWS

A implantação não é automática durante a execução local.

Antes de qualquer implantação:

1. Configure autenticação AWS temporária ou AWS SSO.
2. Revise o template SAM.
3. Avalie os custos dos serviços.
4. Mantenha `ScheduleState=DISABLED`.
5. Configure as variáveis de ambiente necessárias.
6. Execute as etapas de implantação manualmente.
7. Valide os recursos antes de executar consultas ou transformações.

Consulte [docs/aws_deployment.md](docs/aws_deployment.md).

## Limitações conhecidas

- O registro de partições Bronze é manual.
- Os testes completos de integração AWS estão pendentes.
- A validação DuckDB não garante compatibilidade integral com Athena/Iceberg.
- Os dados sintéticos não representam demanda real da Olist.
- A presença de testes no manifesto dbt não comprova que todos foram executados.
- Não há evidência de execução bem-sucedida da Step Functions.
- GitHub OIDC ainda não foi efetivamente exercitado.
- Não há comprovação de execução bem-sucedida de todos os snapshots.
- Dashboard de BI não implementado.
- EventBridge permanece desabilitado.

## Estrutura do repositório

```text
.
├── data/
│   ├── raw/
│   ├── synthetic/
│   └── processed/
├── dbt/
│   ├── models/
│   ├── snapshots/
│   ├── seeds/
│   ├── analyses/
│   └── tests/
├── docker/
├── docs/
│   └── images/
├── infra/
├── ingestion/
├── orchestration/
├── scripts/
├── tests/
└── .github/
    └── workflows/
```

## Licença

O código deste projeto está disponível sob a licença [MIT](LICENSE).

Os dados públicos da Olist seguem a licença CC BY-NC-SA 4.0 e não são redistribuídos neste repositório.

---

**Desenvolvido como projeto de portfólio em Engenharia de Dados.**