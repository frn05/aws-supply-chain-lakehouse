"""Localiza o manifesto mais recente de uma fonte."""

import logging
import os
from typing import Any

LOGGER = logging.getLogger()
LOGGER.setLevel(logging.INFO)


def run(s3: Any, bucket: str, source: str) -> dict[str, Any]:
    if source not in {"olist", "synthetic"}:
        raise ValueError(f"fonte inválida: {source!r}")
    keys: list[str] = []
    kwargs: dict[str, Any] = {"Bucket": bucket, "Prefix": f"bronze/_manifests/{source}/"}
    while True:
        page = s3.list_objects_v2(**kwargs)
        keys += [o["Key"] for o in page.get("Contents", []) if o["Key"].endswith("manifest.json")]
        if not page.get("IsTruncated"):
            break
        kwargs["ContinuationToken"] = page["NextContinuationToken"]
    if not keys:
        LOGGER.info("Nenhum manifesto para %s", source)
        return {"found": False, "source": source}
    return {"found": True, "source": source, "manifest_key": max(keys)}


def handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    import boto3

    return run(boto3.client("s3"), os.environ["DATA_LAKE_BUCKET"], event["source"])
