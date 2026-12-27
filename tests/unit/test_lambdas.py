"""Handlers Lambda testados com um S3 falso, sem AWS."""

import io
import json

import pytest

from orchestration.lambdas import discover_manifest, register_ingestion, validate_files


class FakeS3:
    def __init__(self, objects: dict[str, bytes]):
        self.objects = dict(objects)

    def list_objects_v2(self, Bucket, Prefix, **_):
        keys = sorted(k for k in self.objects if k.startswith(Prefix))
        return {"Contents": [{"Key": k} for k in keys], "IsTruncated": False}

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self.objects[Key])}

    def head_object(self, Bucket, Key):
        return {"ContentLength": len(self.objects[Key])}

    def put_object(self, Bucket, Key, Body, **_):
        self.objects[Key] = Body


MANIFEST_KEY = "bronze/_manifests/olist/run_id=2/manifest.json"
MANIFEST = {
    "run_id": "2",
    "source": "olist",
    "files": [
        {
            "table": "orders",
            "raw_key": "a",
            "raw_bytes": 3,
            "table_key": "b",
            "table_bytes": 2,
            "rows": 1,
        }
    ],
}


@pytest.fixture
def s3():
    return FakeS3(
        {
            "bronze/_manifests/olist/run_id=1/manifest.json": b"{}",
            MANIFEST_KEY: json.dumps(MANIFEST).encode(),
            "a": b"abc",
            "b": b"ab",
        }
    )


def test_discovers_latest_run(s3):
    result = discover_manifest.run(s3, "bucket", "olist")
    assert result == {"found": True, "source": "olist", "manifest_key": MANIFEST_KEY}


def test_reports_when_there_is_no_manifest():
    assert discover_manifest.run(FakeS3({}), "bucket", "olist")["found"] is False


def test_validates_sizes(s3):
    assert validate_files.run(s3, "bucket", MANIFEST_KEY)["rows"] == 1


def test_size_mismatch_fails(s3):
    s3.objects["a"] = b"truncated!"
    with pytest.raises(ValueError, match="tamanho"):
        validate_files.run(s3, "bucket", MANIFEST_KEY)


def test_registers_history_once_per_run(s3):
    summary = {"source": "olist", "run_id": "2", "rows": 1, "files": 1}
    result = register_ingestion.run(s3, "bucket", summary)
    assert result["history_key"] == "bronze/_history/olist/run_id=2.json"
    assert json.loads(s3.objects[result["history_key"]])["status"] == "VALIDATED"
