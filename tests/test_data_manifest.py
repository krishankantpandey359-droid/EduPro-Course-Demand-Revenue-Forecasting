"""Integrity checks for the CSV data manifest."""
import csv
import hashlib
import json
from pathlib import Path

import pytest

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
MANIFEST_PATH = DATA_DIR / "manifest.json"


@pytest.fixture(scope="module")
def manifest():
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def test_manifest_is_valid_json_and_has_expected_tables(manifest):
    assert set(manifest) == {"Users", "Courses", "Transactions", "Teachers"}


@pytest.mark.parametrize("table", ["Users", "Courses", "Transactions", "Teachers"])
def test_manifest_file_exists_relative_to_manifest_directory(manifest, table):
    relative_path = Path(manifest[table]["file"])
    assert not relative_path.is_absolute()
    assert ".." not in relative_path.parts
    assert (DATA_DIR / relative_path).is_file()


@pytest.mark.parametrize("table", ["Users", "Courses", "Transactions", "Teachers"])
def test_manifest_row_count_matches_csv(manifest, table):
    csv_path = DATA_DIR / manifest[table]["file"]
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        row_count = sum(1 for _ in csv.DictReader(handle))
    assert row_count == manifest[table]["rows"]


def test_manifest_declared_teacher_columns_match_csv(manifest):
    csv_path = DATA_DIR / manifest["Teachers"]["file"]
    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        columns = next(csv.reader(handle))
    assert columns == manifest["Teachers"]["columns"]


def test_manifest_sha256_matches_exact_committed_csv_bytes(manifest):
    for table, metadata in manifest.items():
        if table == "manifest_note":
            continue
        csv_path = DATA_DIR / metadata["file"]
        actual_hash = hashlib.sha256(csv_path.read_bytes()).hexdigest()
        assert metadata["sha256"] == actual_hash, table
        assert metadata["file_size_bytes"] == csv_path.stat().st_size, table
        assert metadata["git_blob_sha"], table


def test_unverified_source_tables_remain_unverified(manifest):
    for table in ("Teachers", "Courses", "Transactions"):
        assert manifest[table]["provenance_status"] == "unverified" or (
            "unverified" in manifest[table]["provenance_status"]
        )
        assert manifest[table]["retrieved_date"] is None
        assert manifest[table]["dataset_version"] is None
        assert manifest[table]["licence_status"] == "unverified"
        assert manifest[table]["redistribution_permission"] == "unverified"
