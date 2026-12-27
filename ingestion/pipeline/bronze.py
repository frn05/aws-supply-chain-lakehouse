"""Monta a zona Bronze localmente e, opcionalmente, envia ao S3.

Layout (idêntico em disco e no bucket)::

    bronze/files/<fonte>/run_id=<id>/<arquivo>.csv          original, sem alterações
    bronze/tables/<fonte>/<tabela>/run_id=<id>/part-0.parquet   colunas string + metadados
    bronze/_manifests/<fonte>/run_id=<id>/manifest.json
"""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from ingestion.sources.contracts import ALL_TABLES, METADATA_COLUMNS, Table
from ingestion.validators.csv_validator import validate_csv

LOGGER = logging.getLogger(__name__)
BATCH_SIZE = 50_000


def new_run_id() -> str:
    """Identificador ordenável em UTC (a ordem lexicográfica é a cronológica)."""
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")


def _sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _write_parquet(source: Path, target: Path, table: Table, metadata: tuple[str, ...]) -> None:
    columns = (*table.columns, *METADATA_COLUMNS)
    schema = pa.schema([(name, pa.string()) for name in columns])
    target.parent.mkdir(parents=True, exist_ok=True)
    with (
        source.open(encoding="utf-8-sig", newline="") as handle,
        pq.ParquetWriter(target, schema, compression="snappy") as writer,
    ):
        reader = csv.reader(handle)
        next(reader)
        batch: list[list[str]] = []

        def flush() -> None:
            if batch:
                rows = [dict(zip(columns, (*row, *metadata), strict=True)) for row in batch]
                writer.write_table(pa.Table.from_pylist(rows, schema=schema))
                batch.clear()

        for row in reader:
            batch.append(row)
            if len(batch) >= BATCH_SIZE:
                flush()
        flush()


def build_bronze(
    files: dict[str, Path], source: str, output_dir: Path, run_id: str | None = None
) -> dict[str, Any]:
    """Valida todos os arquivos antes de gravar qualquer um e devolve o manifesto."""
    contracts = ALL_TABLES[source]
    run_id = run_id or new_run_id()
    manifest_key = f"bronze/_manifests/{source}/run_id={run_id}/manifest.json"
    if (output_dir / manifest_key).exists():
        raise FileExistsError(f"run_id {run_id} já existe; o histórico não é sobrescrito")
    rows = {name: validate_csv(path, contracts[name]) for name, path in files.items()}
    ingested_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S.%f")

    entries = []
    for name, path in files.items():
        raw_key = f"bronze/files/{source}/run_id={run_id}/{contracts[name].filename}"
        table_key = f"bronze/tables/{source}/{name}/run_id={run_id}/part-0.parquet"
        (output_dir / raw_key).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, output_dir / raw_key)
        _write_parquet(
            path, output_dir / table_key, contracts[name], (run_id, ingested_at, path.name)
        )
        entries.append(
            {
                "table": name,
                "raw_key": raw_key,
                "raw_bytes": (output_dir / raw_key).stat().st_size,
                "sha256": _sha256(output_dir / raw_key),
                "table_key": table_key,
                "table_bytes": (output_dir / table_key).stat().st_size,
                "rows": rows[name],
            }
        )
        LOGGER.info("%s/%s: %d registros", source, name, rows[name])

    manifest = {
        "run_id": run_id,
        "source": source,
        "is_synthetic": source == "synthetic",
        "ingested_at": ingested_at,
        "manifest_key": manifest_key,
        "files": entries,
    }
    target = output_dir / manifest_key
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def upload_run(s3_client: Any, bucket: str, output_dir: Path, manifest: dict[str, Any]) -> None:
    """Envia os objetos e o manifesto por último, que sinaliza a carga completa."""
    keys = [key for entry in manifest["files"] for key in (entry["raw_key"], entry["table_key"])]
    for key in [*keys, manifest["manifest_key"]]:
        s3_client.upload_file(str(output_dir / key), bucket, key)
        LOGGER.info("Enviado s3://%s/%s", bucket, key)
