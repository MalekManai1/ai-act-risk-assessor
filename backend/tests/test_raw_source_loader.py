"""Tests for local raw AI Act source loading — no network access."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from app.kb.raw_source_loader import (
    CELEX_ID,
    LOCAL_TXT_PATH,
    SOURCE,
    SOURCE_TYPE,
    SOURCE_URL,
    TXT_FILENAME,
    create_or_update_source_metadata,
    load_raw_regulation_text,
    missing_markers,
    prepare_raw_source,
    validate_raw_regulation_text,
)

VALID_SAMPLE_TEXT = """
REGULATION (EU) 2024/1689 OF THE EUROPEAN PARLIAMENT AND OF THE COUNCIL
laying down harmonised rules on artificial intelligence (Artificial Intelligence Act)

Article 5
Prohibited AI practices

Article 6
Classification rules for high-risk AI systems

ANNEX III
High-risk AI systems referred to in Article 6(2)
"""


def test_load_raw_regulation_text_reads_file(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / TXT_FILENAME).write_text(VALID_SAMPLE_TEXT, encoding="utf-8")

    text = load_raw_regulation_text(raw_dir=raw_dir)

    assert "2024/1689" in text
    assert "artificial intelligence" in text


def test_load_raw_regulation_text_raises_when_missing(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Raw AI Act TXT file not found"):
        load_raw_regulation_text(raw_dir=tmp_path)


def test_validate_raw_regulation_text_passes_for_valid_text() -> None:
    assert validate_raw_regulation_text(VALID_SAMPLE_TEXT) is True


def test_validate_raw_regulation_text_fails_for_unrelated_text() -> None:
    unrelated = "This is a generic document about machine learning compliance."
    assert validate_raw_regulation_text(unrelated) is False
    assert "Regulation (EU) 2024/1689" in missing_markers(unrelated)


def test_create_or_update_source_metadata_writes_json(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    prepared_at = datetime(2026, 6, 22, 8, 0, 0, tzinfo=UTC)

    metadata = create_or_update_source_metadata(
        raw_dir=raw_dir,
        prepared_at=prepared_at,
    )

    metadata_path = raw_dir / "source_metadata.json"
    assert metadata_path.is_file()

    saved = json.loads(metadata_path.read_text(encoding="utf-8"))
    assert saved["source"] == SOURCE
    assert saved["source_type"] == SOURCE_TYPE
    assert saved["source_url"] == SOURCE_URL
    assert saved["celex_id"] == CELEX_ID
    assert saved["local_txt_path"] == LOCAL_TXT_PATH
    assert saved["prepared_at"] == prepared_at.isoformat()
    assert saved["kb_version"] == "eu-ai-act-2024-1689-EN-2026-06-22"
    assert metadata["kb_version"] == saved["kb_version"]


def test_prepare_raw_source_validates_and_writes_metadata(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / TXT_FILENAME).write_text(VALID_SAMPLE_TEXT, encoding="utf-8")

    metadata = prepare_raw_source(raw_dir=raw_dir)

    assert (raw_dir / "source_metadata.json").is_file()
    assert metadata["celex_id"] == CELEX_ID


def test_prepare_raw_source_raises_on_invalid_text(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / TXT_FILENAME).write_text("Unrelated content only.", encoding="utf-8")

    with pytest.raises(ValueError, match="Missing expected markers"):
        prepare_raw_source(raw_dir=raw_dir)
