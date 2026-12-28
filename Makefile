IMAGE ?= supply-chain-lakehouse:dev
# Monta o repositório no contêiner; a imagem já traz as dependências.
RUN = docker run --rm --user $(shell id -u):$(shell id -g) -e HOME=/tmp -v "$(CURDIR)":/app $(IMAGE)
# No alvo com AWS, as credenciais temporárias do host são montadas como somente leitura.
ENV_FILE = $(if $(wildcard .env),--env-file .env)
RUN_AWS = docker run --rm --user $(shell id -u):$(shell id -g) $(ENV_FILE) -e HOME=/home/app -v "$(CURDIR)":/app -v "$(HOME)/.aws":/home/app/.aws:ro $(IMAGE)

.PHONY: help build shell test lint generate-schemas check-generated synthetic ingest-olist ingest-synthetic dbt-deps dbt-parse dbt-build docs-check check

help:
	@echo "build test lint check synthetic ingest-olist ingest-synthetic dbt-parse dbt-build shell"

build:
	docker build -f docker/Dockerfile -t $(IMAGE) .

shell:
	docker run --rm -it -v "$(CURDIR)":/app $(IMAGE) bash

test:
	$(RUN) pytest

lint:
	$(RUN) sh -c "ruff check . && yamllint . && cfn-lint infra/template.yaml"

generate-schemas:
	$(RUN) python scripts/generate_schema_files.py

check-generated:
	$(RUN) python scripts/generate_schema_files.py --check

synthetic:
	$(RUN) python -m ingestion.synthetic.generator

ingest-olist:
	$(RUN) python -m ingestion.pipeline.cli --source olist

ingest-synthetic:
	$(RUN) python -m ingestion.pipeline.cli --source synthetic

dbt-deps:
	$(RUN) dbt deps --project-dir dbt

dbt-parse: dbt-deps
	$(RUN) sh -c 'ATHENA_S3_STAGING_DIR=s3://example/athena-results/ ATHENA_S3_DATA_DIR=s3://example/warehouse/ dbt parse --project-dir dbt'

# Usa a AWS e pode gerar custos. Exige infraestrutura implantada.
dbt-build:
	$(RUN_AWS) sh -c "dbt deps --project-dir dbt && dbt build --project-dir dbt"

docs-check:
	$(RUN) python scripts/check_docs.py

check: lint check-generated test docs-check dbt-parse
