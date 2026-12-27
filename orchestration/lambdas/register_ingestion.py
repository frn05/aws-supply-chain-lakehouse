"""Registra o histórico de uma execução validada (idempotente por run_id)."""

import json
import os
from datetime import UTC, datetime
from typing import Any


def run(s3: Any, bucket: str, summary: dict[str, Any]) -> dict[str, Any]:
    key = f"bronze/_history/{summary['source']}/run_id={summary['run_id']}.json"
    record = {**summary, "status": "VALIDATED", "validated_at": datetime.now(UTC).isoformat()}
    s3.put_object(
        Bucket=bucket, Key=key, Body=json.dumps(record).encode(), ContentType="application/json"
    )
    return {**record, "history_key": key}


def handler(event: dict[str, Any], _context: Any) -> dict[str, Any]:
    import boto3

    return run(boto3.client("s3"), os.environ["DATA_LAKE_BUCKET"], event)
