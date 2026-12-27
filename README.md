# AWS Supply Chain Lakehouse

Projeto de portfólio de Engenharia de Dados: integra dados de e-commerce (Olist) e dados
**sintéticos** de Supply Chain em um lakehouse na AWS, com dbt e Apache Iceberg.

> **Estado atual:** scaffold funcional localmente. **Nada foi implantado na AWS.**

## Problema de negócio

Uma operação de e-commerce precisa responder: as entregas chegam no prazo? Quanto custa o
frete? Quais fornecedores atrasam? Onde há ruptura ou excesso de estoque? A Olist cobre
pedidos e entregas; compras e estoque são simulados.

## Arquitetura

```mermaid
flowchart LR
    O[CSVs Olist] --> I[Python: valida e converte]
    G[Gerador sintético] --> I
    I --> B[(S3 Bronze)]
    E[EventBridge] --> S[Step Functions] --> L[Lambdas] --> B
    B --> A[Athena engine 3]
    D[dbt Core em Docker / GitHub Actions] --> A
    A --> SI[(Silver Iceberg)] --> GO[(Gold Iceberg)] --> BI[BI]
```

Detalhes e decisões em [docs/architecture.md](docs/architecture.md).

## Tecnologias

Python 3.12, Docker, Amazon S3, Parquet, Apache Iceberg, Glue Data Catalog, Athena engine 3,
dbt Core 1.11 com dbt-athena 1.11, Lambda, Step Functions, EventBridge, AWS SAM e
GitHub Actions com OIDC.

## Fontes de dados

- **Reais:** [Olist no Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
  CC BY-NC-SA 4.0, download manual. Não incluídos no repositório.
- **Sintéticos:** fornecedores, compras, recebimentos, estoque e reposição, com seed fixa,
  IDs `SYN-` e coluna `is_synthetic`.

Ver [docs/data_sources.md](docs/data_sources.md).

## Indicadores

| Indicador | Origem |
|---|---|
| On-time Delivery Rate, Delivery Lead Time, Freight Cost | **Real** (Olist) |
| Supplier Delivery Performance, PO Cycle Time, Purchase Cost | **Simulado** |
| Stockout Rate, Inventory Turnover, Inventory Coverage | **Simulado** |

Não há OTIF sobre dados da Olist: o dataset não informa quantidade solicitada contra entregue.
Definições em [docs/data_model.md](docs/data_model.md).

## Estado de cada parte

| Situação | Itens |
|---|---|
| **Implementado e testado localmente** | Gerador sintético, validação de CSV, Bronze em Parquet com manifesto, lógica das Lambdas (S3 falso), SQL dos modelos (em DuckDB) |
| **Estruturado, validado só estaticamente** | Projeto dbt (`dbt parse`), snapshots, template SAM (`cfn-lint`), ASL, workflows (`actionlint`) |
| **Dependente de AWS** | Upload ao S3, deploy, `dbt build` no Athena, Iceberg, merge, agendamento, OIDC |
| **Planejado** | Dashboard de BI, testes de integração na AWS, alertas, role de deploy de infraestrutura |

O Dockerfile ainda não foi construído (não havia Docker no ambiente de criação).

## Estrutura

```text
data/            dados locais (ignorados pelo Git)
ingestion/       contratos, gerador sintético, validação e Bronze
dbt/             modelos, macros, snapshots, testes, seeds e análises de KPI
orchestration/   Lambdas e máquina de estados
infra/           template AWS SAM
docker/          imagem e dependências
tests/           unit, integration (pendente) e data_quality
scripts/         geração de YAML e verificação de links
docs/            documentação técnica
```

## Execução local

Pré-requisitos: Docker e GNU Make (Linux, macOS ou WSL2). Não são necessárias credenciais AWS.

```bash
make build
make test
make synthetic          # grava data/synthetic/
make ingest-synthetic   # grava data/processed/bronze/
make check              # lint, testes, links e dbt parse (dbt deps baixa o dbt_utils)
```

Com os CSVs em `data/raw/olist/`, rode `make ingest-olist`. Gere os sintéticos **depois** do
download para reutilizar os `product_id` reais. Sem Docker, ver
[docs/development_guide.md](docs/development_guide.md).

## Custos e limitações

- Recursos serverless também geram cobrança. Leia [docs/cost_analysis.md](docs/cost_analysis.md)
  **antes** de qualquer deploy.
- No AWS Free Plan a conta é encerrada ao fim do prazo ou dos créditos.
- DuckDB não reproduz Athena/Iceberg; a validação final depende da AWS.
- O dataset é histórico (2016 a 2018) e o uso é não comercial.

## Roadmap

1. Baixar a Olist e validar os contratos com os arquivos reais.
2. Construir a imagem Docker e rodar `make check`.
3. Orçamento e alertas na AWS; implantar a infraestrutura `dev`.
4. Primeira carga e `dbt build` no Athena; ajustar incompatibilidades.
5. Habilitar OIDC no GitHub Actions.
6. Dashboard de BI e testes de integração.

Próximo passo detalhado: [docs/aws_deployment.md](docs/aws_deployment.md).

## Licença

Código sob [MIT](LICENSE). Dados da Olist seguem a licença própria.
