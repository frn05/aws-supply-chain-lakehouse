"""Gera os YAML do dbt e as tabelas Glue da Bronze a partir dos contratos.

Uso: `python scripts/generate_schema_files.py` (grava) ou `--check` (falha se desatualizado).
"""

import sys
from pathlib import Path

import yaml

from ingestion.sources.contracts import ALL_TABLES, METADATA_COLUMNS

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "dbt/models/staging/sources.yml"
TEMPLATE = ROOT / "infra/template.yaml"
BEGIN = "  # BEGIN GENERATED BRONZE TABLES\n"
END = "  # END GENERATED BRONZE TABLES\n"
HEADER = "# Gerado por scripts/generate_schema_files.py. Não edite manualmente.\n"


def sources_yaml() -> str:
    sources = [
        {
            "name": source,
            "schema": "{{ env_var('GLUE_BRONZE_DATABASE', 'supply_chain_dev_bronze') }}",
            "description": (
                "Dados SINTÉTICOS"
                if source == "synthetic"
                else "Dataset público Olist"
            ),
            "tables": [
                {
                    "name": name,
                    "identifier": f"{source}_{name}",
                    "columns": [
                        {"name": column}
                        for column in (*table.columns, *METADATA_COLUMNS)
                    ],
                }
                for name, table in tables.items()
            ],
        }
        for source, tables in ALL_TABLES.items()
    ]

    return HEADER + yaml.safe_dump(
        {"version": 2, "sources": sources},
        sort_keys=False,
        width=100,
    )


def glue_tables() -> str:
    blocks = []

    for source, tables in ALL_TABLES.items():
        for name, table in tables.items():
            logical = "Bronze" + "".join(
                part.title() for part in f"{source}_{name}".split("_")
            )

            columns = "\n".join(
                f"            - {{Name: {column}, Type: string}}"
                for column in (*table.columns, *METADATA_COLUMNS)
            )

            blocks.append(
                f"""  {logical}:
    Type: AWS::Glue::Table
    Properties:
      CatalogId: !Ref AWS::AccountId
      DatabaseName: !Ref BronzeDatabase
      TableInput:
        Name: {source}_{name}
        TableType: EXTERNAL_TABLE
        PartitionKeys:
          - {{Name: run_id, Type: string}}
        Parameters: {{classification: parquet, EXTERNAL: "TRUE"}}
        StorageDescriptor:
          Location: !Sub s3://${{DataLakeBucket}}/bronze/tables/{source}/{name}/
          InputFormat: org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat
          OutputFormat: org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat
          SerdeInfo:
            SerializationLibrary: org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe
          Columns:
{columns}
"""
            )

    return "\n".join(blocks)


def render_template(current: str) -> str:
    head, rest = current.split(BEGIN, maxsplit=1)
    _, tail = rest.split(END, maxsplit=1)

    return head + BEGIN + glue_tables() + "\n" + END + tail


def main() -> int:
    expected = {
        SOURCES: sources_yaml(),
        TEMPLATE: render_template(TEMPLATE.read_text(encoding="utf-8")),
    }

    stale = [
        path
        for path, content in expected.items()
        if not path.exists()
        or path.read_text(encoding="utf-8") != content
    ]

    if "--check" in sys.argv:
        for path in stale:
            print(f"desatualizado: {path.relative_to(ROOT)}")
        return 1 if stale else 0

    for path in stale:
        path.write_text(
            expected[path],
            encoding="utf-8",
            newline="\n",
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
