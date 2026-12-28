# Guia de desenvolvimento

## Sem Docker

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r docker/requirements.txt
export PYTHONPATH=. DBT_PROFILES_DIR=dbt
pytest
ruff check . && ruff format --check .
yamllint . && cfn-lint infra/template.yaml
python scripts/generate_schema_files.py --check
python scripts/check_docs.py
dbt deps --project-dir dbt && dbt parse --project-dir dbt
```

O perfil Athena exige `ATHENA_S3_STAGING_DIR` e `ATHENA_S3_DATA_DIR`. Para `parse` ou
`compile` sem executar consultas AWS, use valores placeholder válidos:

```bash
export AWS_REGION=us-east-2
export ATHENA_WORKGROUP=supply-chain-dev
export ATHENA_S3_STAGING_DIR=s3://example/athena-results/
export ATHENA_S3_DATA_DIR=s3://example/warehouse/
export GLUE_BRONZE_DATABASE=supply_chain_dev_bronze
```

No PowerShell, ative com `.venv\Scripts\Activate.ps1` e defina `$env:PYTHONPATH="."`.

## Convenções

- Python com type hints, `logging` e Ruff (linha de 100 colunas).
- Colunas novas entram em `ingestion/sources/contracts.py`; depois `make generate-schemas`.
  `sources.yml` e o bloco de tabelas Glue do template são gerados: não edite à mão.
- Escreva o teste antes da regra.
- SQL em minúsculas, CTEs nomeadas, dependências por `source()` e `ref()`.

## Testes

| Camada | O que cobre |
|---|---|
| `tests/unit/` | gerador, validação, Bronze, Lambdas |
| `tests/data_quality/` | SQL dos modelos em DuckDB via sqlglot, testes de `schema.yml`, KPIs |
| `dbt/tests/` e `schema.yml` | qualidade no Athena (`dbt build`) |
| `tests/integration/` | pendente: requer AWS |

O teste em DuckDB substitui `date_spine_days` e `day_of_week` e ignora configurações de
materialização. Ele não comprova compatibilidade com Athena.

## Dependências

Versões diretas fixadas em `docker/requirements.txt`; dbt_utils em `dbt/packages.yml`.
Não há lockfile das dependências transitivas (pendência). Ao atualizar, mantenha dbt-core e
dbt-athena na mesma série minor e rode todos os testes.
