"""Validação de contratos CSV e conversão para a zona Bronze."""

import json

import pyarrow.parquet as pq
import pytest

from ingestion.pipeline.bronze import build_bronze, upload_run
from ingestion.sources.contracts import OLIST_TABLES
from ingestion.validators.csv_validator import ValidationError, validate_csv

REVIEWS = OLIST_TABLES["order_reviews"]


def write_reviews(directory, header=None, rows=('r1,o1,5,,"linha 1\nlinha 2",2018-01-01,x',)):
    path = directory / REVIEWS.filename
    lines = [header or ",".join(REVIEWS.columns), *rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def test_multiline_comment_counts_as_one_row(tmp_path):
    assert validate_csv(write_reviews(tmp_path), REVIEWS) == 1


def test_bom_in_header_is_accepted(tmp_path):
    path = write_reviews(tmp_path)
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    assert validate_csv(path, REVIEWS) == 1


@pytest.mark.parametrize(
    ("header", "rows", "message"),
    [
        ("a,b", ("1,2",), "cabeçalho"),
        (None, (), "sem linhas"),
        (None, ("r1,o1",), "colunas"),
    ],
)
def test_invalid_files_are_rejected(tmp_path, header, rows, message):
    with pytest.raises(ValidationError, match=message):
        validate_csv(write_reviews(tmp_path, header, rows), REVIEWS)


def test_build_bronze_keeps_original_and_writes_string_parquet(tmp_path):
    source = write_reviews(tmp_path)
    files = {"order_reviews": source}
    manifest = build_bronze(files, "olist", tmp_path / "out", "20260101T000000Z")
    entry = manifest["files"][0]
    root = tmp_path / "out"
    assert (root / entry["raw_key"]).read_bytes() == source.read_bytes()
    table = pq.read_table(root / entry["table_key"], partitioning=None)
    assert table.num_rows == 1
    assert table.column("review_score").to_pylist() == ["5"]
    assert table.column("_run_id").to_pylist() == ["20260101T000000Z"]
    stored = json.loads((root / manifest["manifest_key"]).read_text(encoding="utf-8"))
    assert stored == manifest


def test_existing_run_is_never_overwritten(tmp_path):
    source = write_reviews(tmp_path)
    args = ({"order_reviews": source}, "olist", tmp_path / "out", "20260101T000000Z")
    build_bronze(*args)
    with pytest.raises(FileExistsError):
        build_bronze(*args)


def test_upload_sends_manifest_last(tmp_path):
    source = write_reviews(tmp_path)
    files = {"order_reviews": source}
    manifest = build_bronze(files, "olist", tmp_path / "out", "20260101T000000Z")
    calls = []

    class FakeS3:
        def upload_file(self, filename, bucket, key, ExtraArgs=None):
            calls.append(key)

    upload_run(FakeS3(), "bucket", tmp_path / "out", manifest)
    assert len(calls) == 3
    assert calls[-1] == manifest["manifest_key"]
