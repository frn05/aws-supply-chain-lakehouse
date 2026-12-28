# AWS Supply Chain Lakehouse

Projeto de portfólio de Engenharia de Dados para integrar dados de e-commerce da Olist e
dados sintéticos de cadeia de suprimentos em um lakehouse na AWS.

O projeto usa Python para gerar e validar dados, Apache Iceberg e Amazon Athena para
transformações, dbt para modelagem e testes, AWS SAM para infraestrutura e GitHub Actions
para validação contínua.

> Este repositório é um projeto funcional para ambiente local e validação AWS. Recursos
> adicionais só são descritos como implantados quando há evidência verificável.

## Problema de negócio

Uma operação de supply chain precisa responder:

- As entregas da Olist chegam no prazo?
- Qual é o custo médio de frete?
- Como fornecedores e ordens de compra sintéticas performam?
- Onde ocorre ruptura de estoque?
- Qual é o giro e a cobertura de estoque?

O dataset Olist fornece dados reais de pedidos, clientes, vendedores, produtos e entregas.
Os dados sintéticos complementam fornecedores, compras, recebimentos, estoque e reposição.

## Arquitetura

```mermaid
flowchart LR
    O[CSVs Olist] --> I[Python: contratos e validação]
    G[Gerador sintético] --> I
    I --> B[(S3 Bronze: Parquet)]
    E[EventBridge: desabilitado] --> S[Step Functions]
    S --> L[Lambdas]
    L --> H[Manifesto e histórico Bronze]
    B --> A[Athena Engine 3]
    C[Glue Data Catalog] --- B
    D[dbt Core em Docker] --> A
    A --> SI[(Silver Iceberg)] --> GO[(Gold Iceberg)]
```

A arquitetura detalhada está em [docs/architecture.md](docs/architecture.md).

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
- GitHub Actions e AWS OIDC

## Status do projeto

| Situação | Conteúdo |
|---|---|
| Implementado e testado localmente | Gerador sintético, contratos CSV, validação, geração Bronze em Parquet, Lambdas com fakes de S3 e testes unitários |
| Validado estaticamente | Template SAM, máquina de estados, workflows, dbt project e links internos |
| Implantado na AWS | Stack CloudFormation `supply-chain-dev` em `CREATE_COMPLETE`, com 34 recursos e bucket S3 criado; cargas Bronze enviadas e 17 tabelas Bronze registradas no Glue |
| Executado contra Athena | 1.730.905 registros Bronze validados nas 17 tabelas; fatos Gold materializados e consultáveis; os dois fatos de estoque reconstruídos como tabelas Iceberg com particionamento mensal |
| Validado por dbt no Athena | 11 testes dos dois fatos de estoque aprovados em execução histórica |
| Planejado ou não comprovado | Dashboard de BI, testes de integração AWS completos, alarmes e alertas; execução bem-sucedida da Step Functions e exercício efetivo do OIDC não comprovados |

A implantação acima está limitada aos recursos e execuções historicamente confirmados:
não generaliza que todos os componentes AWS foram testados.

O histórico de números documentado abaixo não substitui capturas atuais. Os números são
informações validadas em data anterior e devem ser reconferidos antes de publicação.

## Fontes de dados

- **Olist:** dados públicos de e-commerce. Licença CC BY-NC-SA 4.0. Os CSVs não são
  distribuídos neste repositório. Download e contratos em [docs/data_sources.md](docs/data_sources.md).
- **Sintéticos:** fornecedores, ordens de compra, recebimentos, inventário e movimentações.
  Seed fixa `42`, período `2017-01-01` a `2018-08-31` e identificação pelo campo
  `is_synthetic`.

## Fluxo de dados

1. CSVs são validados por contratos centralizados.
2. Cada carga recebe um `run_id` UTC.
3. O pipeline grava CSV original, Parquet, colunas de auditoria e manifesto.
4. O upload envia os objetos para os prefixos Bronze no S3.
5. As Lambdas localizam o manifesto, verificam os arquivos e registram o histórico.
6. O dbt lê as fontes Bronze pelo Glue Data Catalog.
7. O staging cria tabelas tipadas e deduplicadas na Silver.
8. Os marts criam dimensões e fatos Iceberg na Gold.
9. Snapshots registram mudanças históricas de produtos e fornecedores.

## Camadas

| Camada | Armazenamento | Conteúdo |
|---|---|---|
| Bronze | S3 `bronze/files/` e `bronze/tables/` | CSV original e Parquet externo; particionamento Hive por `run_id` |
| Silver | S3 `warehouse/`, schema `supply_chain_dev_silver` | Tabelas e views Iceberg tipadas e deduplicadas |
| Gold | S3 `warehouse/`, schema `supply_chain_dev_gold` | Dimensões e fatos Iceberg |
| Snapshots | Schema `supply_chain_dev_snapshots` | Histórico SCD Type 2 de produtos e fornecedores |

Os prefixos físicos e os nomes dos schemas podem variar por variáveis de ambiente.

## Modelagem dbt

O projeto contém staging por fonte, transformações intermediate e marts dimensionais.

- Dimensões: data, produto, cliente, vendedor, fornecedor e armazém.
- Fatos: pedidos, entregas, compras, movimentos de estoque e inventário diário.
- `fct_inventory_daily` e `fct_inventory_movements` são modelos `table` reconstruídos
  integralmente em cada execução.
- `fct_inventory_daily` usa particionamento mensal Iceberg por `snapshot_date`.
- `fct_inventory_movements` usa particionamento mensal Iceberg por `movement_date`.
- `snp_products` e `snp_suppliers` usam snapshots Iceberg SCD Type 2.

Detalhes em [docs/data_model.md](docs/data_model.md).

## AWS e orquestração

O SAM declara S3, Glue, Athena, Lambdas, Step Functions, um EventBridge Rule e roles IAM.
O agendamento deve permanecer desabilitado. O workflow de deploy só pode criar recursos
quando a variável de controle está habilitada e o GitHub environment está configurado.

As credenciais podem ser temporárias por AWS SSO ou perfil local. A integração GitHub OIDC
está configurada no template e no workflow, mas não foi comprovadamente exercitada.
Access Keys não devem ser adicionadas ao repositório.

Plano de implantação em [docs/aws_deployment.md](docs/aws_deployment.md).

## Testes e validações

- Testes unitários para gerador, contratos, pipeline, Lambdas e validadores.
- Validação local de SQL com DuckDB; esta validação não prova compatibilidade Athena.
- dbt generic tests e custom tests.
- `dbt parse` valida o projeto sem executar consultas.
- `dbt compile` gera SQL sem depender da execução dos modelos.
- Testes de integração AWS estão pendentes.

O conteúdo declarado em `manifest.json` representa recursos encontrados pelo dbt. Somente
um resultado registrado em `run_results.json` comprova uma execução específica.

## Evidências do projeto

Esta seção deve conter apenas screenshots e outputs obtidos na conta ou ferramenta usada
para este projeto.

Estrutura sugerida:

```text
docs/images/aws/
docs/images/dbt/
```

Capturas a adicionar somente quando existirem:

- AWS: layout do S3, tabelas Glue, consultas Athena, Step Functions, Lambdas,
  EventBridge desabilitado, stack CloudFormation e role OIDC.
- dbt: `dbt parse`, `dbt compile`, `dbt run/build`, `dbt test`, snapshots,
  documentação/linhagem e contagens Gold.

Capturas existentes que não expõem credenciais ou dados sensíveis podem ser exibidas aqui
e devem ser verificadas novamente antes da publicação:

- [Linhagem dbt](docs/images/dbt-lineage-overview.png)
- [Linhagem do fato de inventário diário](docs/images/dbt-lineage-inventory-daily.png)
- [Sources dbt](docs/images/dbt-sources.png)
- [Validação Athena dos fatos de estoque](docs/images/aws-athena-gold-validation.png)

As demais capturas AWS locais devem passar por revisão de PII/conta antes da publicação.
Não devem ser usadas imagens genéricas como evidência. Nenhuma captura pode mostrar
Access Keys, tokens, IDs de sessão, IDs de conta ou dados pessoais desnecessários.

## Resultados históricos

Os números abaixo são resultados históricos confirmados e não representam nova execução:

- Stack `supply-chain-dev`: `CREATE_COMPLETE`, com 34 recursos.
- Bucket S3 criado e cargas Bronze enviadas.
- 17 tabelas Bronze registradas no Glue.
- 1.730.905 registros validados no Athena nas 17 tabelas Bronze.
- Fatos Gold materializados e consultáveis no Athena.
- `fct_inventory_daily`: 91.200 registros.
- `fct_inventory_movements`: 76.337 registros.
- Os dois fatos foram reconstruídos como tabelas Iceberg com particionamento mensal.
- 11 testes dbt dos dois fatos aprovados.
- Zero duplicidades nas chaves compostas verificadas.
- Período sintético dos fatos: `2017-01-01` a `2018-08-31`.

Historicamente, o manifesto dbt também registrou 30 modelos, 98 data tests declarados,
17 sources e 2 snapshots. Esses números não significam que todos os snapshots ou os 98
testes foram executados com sucesso.

## Segurança

- Bucket privado com bloqueio de acesso público.
- SSE-S3 e transporte HTTPS obrigatório.
- OIDC com subject limitado ao repositório e ao environment GitHub.
- Lambdas com permissões específicas para os prefixos usados.
- Nenhuma Access Key ou secret deve ser versionada.

## Custos

Os recursos potencialmente cobrados incluem S3, Athena, Glue, Lambda, Step Functions,
CloudWatch Logs e GitHub Actions. Leia [docs/cost_analysis.md](docs/cost_analysis.md)
antes de qualquer deploy ou consulta AWS.

O limite de bytes por consulta é uma proteção técnica, não uma garantia de custo zero.

## Execução local

Pré-requisitos:

- Docker Desktop ou Docker Engine.
- GNU Make no Linux/macOS/WSL.
- Python 3.12 para execução sem Docker.

```bash
make build
make test
make synthetic
make ingest-synthetic
make check
```

Para a Olist, baixe os CSVs autorizados em `data/raw/olist/` e execute:

```bash
make ingest-olist
```

Sem Docker:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r docker/requirements.txt
pytest
export ATHENA_S3_STAGING_DIR=s3://example/athena-results/
export ATHENA_S3_DATA_DIR=s3://example/warehouse/
dbt deps --project-dir dbt
dbt parse --project-dir dbt
```

Este projeto não pressupõe Docker instalado ou AWS configurada para testes locais.

## Execução na AWS

Não execute deploy ou consultas AWS sem revisar custos e credenciais.

1. Configure AWS SSO ou perfil local temporário.
2. Revise o template SAM.
3. Implante manualmente com o SAM e mantenha `ScheduleState=DISABLED`.
4. Preencha o `.env` apenas com os valores necessários e ignore-o pelo Git.
5. Faça upload das cargas Bronze.
6. Execute a máquina de estados manualmente.
7. Rode `dbt build` somente após o ambiente estar disponível.

Os passos detalhados estão em [docs/aws_deployment.md](docs/aws_deployment.md).

## Limitações conhecidas

- O registro de partições Bronze é manual.
- Os testes de integração AWS não estão implementados.
- A validação DuckDB não prova compatibilidade Athena/Iceberg.
- Os dados sintéticos não representam demanda real da Olist.
- O snapshot de 98 testes no manifest representa testes declarados, não resultados executados.
- A Step Functions não possui evidência de execução bem-sucedida neste projeto.
- O OIDC não foi comprovadamente exercitado.
- Não foi comprovado que todos os snapshots dbt foram executados com sucesso.
- Dashboard de BI não está implementado.

## Estrutura do repositório

```text
data/             dados locais ignorados pelo Git
dbt/              projetos, modelos, snapshots, seeds e testes dbt
docker/           imagem e dependências
docs/             documentação técnica
infra/            template SAM/CloudFormation
ingestion/        contratos, gerador, validação e pipeline Bronze
orchestration/    Lambdas e Step Functions
scripts/          geração de schemas e validações
tests/            testes unitários e data quality
.github/workflows/ validação e deploy manual controlado
```

## Licença

Código sob [MIT](LICENSE). Dados da Olist seguem a licença CC BY-NC-SA 4.0 e não são
publicados neste repositório.
