"""Confere se os objetos do manifesto existem e têm o tamanho declarado."""

import json
import os
from typing import Any


def run(s3: Any, bucket: str, manifest_key: str) -> dict[str, Any]:
    manifest = json.loads(s3.get_object(Bucket=bucket, Key=manifest_key)["Body"].read())
    if not manifest.get("files"):
        raise ValueError("manifesto sem arquivos")
    for entry in manifest["files"]:
        for key_field, size_field in (("raw_key", "raw_bytes"), ("table_key", "table_bytes")):
            actual = s3.head_object(Bucket=bucket, Key=entry[key_field])["ContentLength"]
            if actual != entry[size_field]:
                raise ValueError(
                    f"tamanho divergente em {entry[key_field]}: {actual} != {entry[size_field]}"
                )
    return {
        "source": manifest["source"],
        "run_id": manifest["run_id"],
        "files": len(manifest["files"]),
        "rows": sum(entry["rows"] for entry in manifest["files"]),
    }


def handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    import boto3

    return run(boto3.client("s3"), os.environ["DATA_LAKE_BUCKET"], event["manifest_key"])
