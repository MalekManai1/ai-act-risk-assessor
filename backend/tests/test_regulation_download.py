"""Tests for EU AI Act PDF ingestion — no network access required."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import fitz
import pytest

from app.kb.download_regulation import (
    CELEX_ID,
    METADATA_FILENAME,
    PDF_FILENAME,
    SOURCE_URL,
    TEXT_FILENAME,
    RegulationIngestError,
    build_metadata,
    ingest_regulation_from_pdf,
    pdf_to_plain_text,
    resolve_pdf_path,
    save_artifacts,
)

SAMPLE_PDF_TEXT = (
    "REGULATION (EU) 2024/1689\n"
    "of the European Parliament and of the Council\n"
    "laying down harmonised rules on artificial intelligence\n\n"
    "Article 1\n"
    "Subject matter\n"
    "The purpose of this Regulation is to improve the functioning of the internal market."
)


def create_sample_pdf(path: Path, text: str = SAMPLE_PDF_TEXT) -> Path:
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), text)
    document.save(path)
    document.close()
    return path


def test_pdf_to_plain_text_extracts_content(tmp_path: Path) -> None:
    pdf_path = create_sample_pdf(tmp_path / "sample.pdf")
    text = pdf_to_plain_text(pdf_path)

    assert "REGULATION (EU) 2024/1689" in text
    assert "Article 1" in text
    assert "Subject matter" in text
    assert len(text.strip()) > 0


def test_pdf_to_plain_text_raises_when_file_missing(tmp_path: Path) -> None:
    with pytest.raises(RegulationIngestError, match="PDF file not found"):
        pdf_to_plain_text(tmp_path / "missing.pdf")


def test_pdf_to_plain_text_raises_on_invalid_file(tmp_path: Path) -> None:
    invalid_pdf = tmp_path / "invalid.pdf"
    invalid_pdf.write_text("not a pdf", encoding="utf-8")

    with pytest.raises(RegulationIngestError, match="Failed to open PDF"):
        pdf_to_plain_text(invalid_pdf)


def test_save_artifacts_writes_files(tmp_path: Path) -> None:
    ingested_at = datetime(2026, 6, 18, 12, 0, 0, tzinfo=UTC)
    metadata = build_metadata(ingested_at, tmp_path / PDF_FILENAME)

    paths = save_artifacts("Sample extracted text.", metadata, raw_dir=tmp_path)

    assert (tmp_path / TEXT_FILENAME).is_file()
    assert (tmp_path / METADATA_FILENAME).is_file()
    assert paths["text"] == tmp_path / TEXT_FILENAME


def test_metadata_contains_required_fields(tmp_path: Path) -> None:
    ingested_at = datetime(2026, 6, 18, 12, 0, 0, tzinfo=UTC)
    metadata = build_metadata(ingested_at, tmp_path / PDF_FILENAME)

    assert metadata["source_url"] == SOURCE_URL
    assert metadata["celex_id"] == CELEX_ID
    assert metadata["ingested_at"] == ingested_at.isoformat()
    assert metadata["kb_version"] == "eu-ai-act-2024-1689-EN-2026-06-18"
    assert metadata["format"] == "pdf"


def test_ingest_regulation_from_pdf_saves_all_artifacts(tmp_path: Path) -> None:
    pdf_path = create_sample_pdf(tmp_path / PDF_FILENAME)

    result = ingest_regulation_from_pdf(pdf_path=pdf_path, raw_dir=tmp_path)

    assert (tmp_path / PDF_FILENAME).is_file()
    assert (tmp_path / TEXT_FILENAME).read_text(encoding="utf-8")
    assert (tmp_path / METADATA_FILENAME).is_file()

    metadata = json.loads((tmp_path / METADATA_FILENAME).read_text(encoding="utf-8"))
    assert metadata["source_url"] == SOURCE_URL
    assert metadata["celex_id"] == CELEX_ID
    assert metadata["ingested_at"]
    assert metadata["kb_version"].startswith("eu-ai-act-2024-1689-EN-")

    assert result["celex_id"] == CELEX_ID


def test_ingest_copies_external_pdf_into_raw_dir(tmp_path: Path) -> None:
    external_pdf = create_sample_pdf(tmp_path / "external.pdf")

    result = ingest_regulation_from_pdf(pdf_path=external_pdf, raw_dir=tmp_path / "raw")

    assert (tmp_path / "raw" / PDF_FILENAME).is_file()
    assert "warning" in result


def test_ingest_uses_default_pdf_in_raw_dir(tmp_path: Path) -> None:
    create_sample_pdf(tmp_path / PDF_FILENAME)

    result = ingest_regulation_from_pdf(raw_dir=tmp_path)

    assert result["pdf_path"] == tmp_path / PDF_FILENAME
    assert (tmp_path / TEXT_FILENAME).is_file()


def test_resolve_pdf_path_raises_with_clear_message(tmp_path: Path) -> None:
    with pytest.raises(RegulationIngestError, match="Official regulation PDF not found"):
        resolve_pdf_path(None, raw_dir=tmp_path)
