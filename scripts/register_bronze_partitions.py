"""Registra no Glue as partições run_id criadas pelo pipeline Bronze.

Execute após enviar uma ou mais execuções para o S3:
python scripts/register_bronze_partitions.py --database supply_chain_dev_bronze --bucket <bucket>

O script usa a identidade AWS configurada localmente (SSO/perfil/OIDC) e não lê os dados.
"""

from __future__ import annotations

import argparse
import copy
import logging
from urllib.parse import urlparse

import boto3
from botocore.exceptions import ClientError

LOGGER = logging.getLogger("register_bronze_partitions")
BATCH_SIZE = 100


def _s3_location(location: str) -> tuple[str, str]:
    parsed = urlparse(location)
    if parsed.scheme != "s3" or not parsed.netloc:
        raise ValueError(f"Localização S3 inválida no Glue: {location}")
    return parsed.netloc, parsed.path.lstrip("/").rstrip("/") + "/"


def _run_ids(s3, bucket: str, prefix: str) -> list[str]:
    paginator = s3.get_paginator("list_objects_v2")
    values: set[str] = set()
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix, Delimiter="/"):
        for item in page.get("CommonPrefixes", []):
            folder = item["Prefix"][len(prefix) :].strip("/")
            if folder.startswith("run_id="):
                run_id = folder.removeprefix("run_id=")
                if run_id:
                    values.add(run_id)
    return sorted(values)


def register(database: str, bucket: str, region: str) -> int:
    glue = boto3.client("glue", region_name=region)
    s3 = boto3.client("s3", region_name=region)
    paginator = glue.get_paginator("get_tables")
    registered = 0

    for page in paginator.paginate(DatabaseName=database):
        for table in page.get("TableList", []):
            partition_keys = table.get("PartitionKeys", [])
            if [key.get("Name") for key in partition_keys] != ["run_id"]:
                continue

            table_name = table["Name"]
            table_bucket, prefix = _s3_location(table["StorageDescriptor"]["Location"])
            if table_bucket != bucket:
                LOGGER.warning(
                    "Ignorando %s: bucket %s diferente de %s",
                    table_name,
                    table_bucket,
                    bucket,
                )
                continue

            run_ids = _run_ids(s3, bucket, prefix)
            if not run_ids:
                LOGGER.info("%s: nenhuma partição encontrada", table_name)
                continue

            storage_descriptor = copy.deepcopy(table["StorageDescriptor"])
            for start in range(0, len(run_ids), BATCH_SIZE):
                batch = run_ids[start : start + BATCH_SIZE]
                inputs = []
                for run_id in batch:
                    descriptor = copy.deepcopy(storage_descriptor)
                    descriptor["Location"] = f"s3://{bucket}/{prefix}run_id={run_id}/"
                    inputs.append({"Values": [run_id], "StorageDescriptor": descriptor})

                response = glue.batch_create_partition(
                    DatabaseName=database, TableName=table_name, PartitionInputList=inputs
                )
                errors = response.get("Errors", [])
                fatal = [
                    error for error in errors
                    if error.get("ErrorDetail", {}).get("ErrorCode") != "AlreadyExistsException"
                ]
                if fatal:
                    raise RuntimeError(f"Falha ao registrar partições de {table_name}: {fatal}")
                registered += len(inputs) - len(errors)
                LOGGER.info("%s: %d partições verificadas", table_name, len(inputs))

    return registered


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--region", default="us-east-2")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        count = register(args.database, args.bucket, args.region)
    except ClientError as exc:
        raise SystemExit(f"Erro AWS: {exc}") from exc
    print(f"Novas partições registradas: {count}")


if __name__ == "__main__":
    main()
