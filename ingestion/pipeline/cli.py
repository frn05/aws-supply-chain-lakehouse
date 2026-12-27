"""CLI de ingestão: `python -m ingestion.pipeline.cli --source olist [--upload]`."""

import argparse
import logging
import os
import sys
from pathlib import Path

from ingestion.pipeline.bronze import build_bronze, upload_run
from ingestion.sources.contracts import ALL_TABLES
from ingestion.validators.csv_validator import ValidationError

LOGGER = logging.getLogger(__name__)
DEFAULT_DIRS = {"olist": Path("data/raw/olist"), "synthetic": Path("data/synthetic")}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingestão para a zona Bronze")
    parser.add_argument("--source", choices=sorted(ALL_TABLES), required=True)
    parser.add_argument("--input-dir", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    parser.add_argument(
        "--upload", action="store_true", help="envia ao bucket DATA_LAKE_BUCKET (usa a AWS)"
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    bucket = os.getenv("DATA_LAKE_BUCKET", "")
    if args.upload and not bucket:
        parser.error("--upload exige a variável DATA_LAKE_BUCKET")

    input_dir = args.input_dir or DEFAULT_DIRS[args.source]
    files = {name: input_dir / t.filename for name, t in ALL_TABLES[args.source].items()}
    try:
        manifest = build_bronze(files, args.source, args.output_dir)
    except (ValidationError, FileExistsError) as error:
        LOGGER.error("Ingestão abortada: %s", error)
        return 1
    if args.upload:
        import boto3  # importado só quando há acesso à AWS

        upload_run(boto3.client("s3"), bucket, args.output_dir, manifest)
    LOGGER.info("Concluído: run_id=%s", manifest["run_id"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
