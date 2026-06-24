"""Ingest the EU AI Act (Regulation (EU) 2024/1689) from an official PDF.

Usage:
    python -m app.kb.download_regulation
    python -m app.kb.download_regulation --from-pdf path/to/regulation.pdf

Place the official EUR-Lex PDF at:
    backend/app/kb/raw/eu_ai_act_2024_1689.pdf

Then run the module to extract plain text and write source metadata.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

import fitz

SOURCE_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32024R1689"
)
CELEX_ID = "32024R1689"
TITLE = "Regulation (EU) 2024/1689 — Artificial Intelligence Act"
LANGUAGE = "EN"
SOURCE_NAME = "EUR-Lex"
SOURCE_FORMAT = "pdf"

RAW_DIR = Path(__file__).parent / "raw"
PDF_FILENAME = "eu_ai_act_2024_1689.pdf"
TEXT_FILENAME = "eu_ai_act_2024_1689.txt"
METADATA_FILENAME = "source_metadata.json"


class RegulationIngestError(Exception):
    """Raised when the regulation PDF cannot be read or processed."""


def build_kb_version(ingested_at: datetime) -> str:
    date_part = ingested_at.strftime("%Y-%m-%d")
    return f"eu-ai-act-2024-1689-EN-{date_part}"


def pdf_to_plain_text(pdf_path: Path) -> str:
    if not pdf_path.is_file():
        raise RegulationIngestError(f"PDF file not found: {pdf_path}")

    try:
        document = fitz.open(pdf_path)
    except Exception as exc:
        raise RegulationIngestError(
            f"Failed to open PDF '{pdf_path}': {exc}"
        ) from exc

    try:
        pages: list[str] = []
        for page in document:
            page_text = page.get_text("text")
            if page_text and page_text.strip():
                pages.append(page_text.strip())

        if not pages:
            raise RegulationIngestError(
                f"No extractable text found in PDF '{pdf_path}'."
            )

        text = "\n\n".join(pages)
    except RegulationIngestError:
        raise
    except Exception as exc:
        raise RegulationIngestError(
            f"Failed to extract text from PDF '{pdf_path}': {exc}"
        ) from exc
    finally:
        document.close()

    lines = [line.strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

    if not cleaned:
        raise RegulationIngestError(
            "Text extraction produced empty content — PDF may be image-only or corrupted."
        )

    return cleaned


def build_metadata(ingested_at: datetime, pdf_path: Path) -> dict[str, str]:
    return {
        "title": TITLE,
        "source": SOURCE_NAME,
        "source_url": SOURCE_URL,
        "celex_id": CELEX_ID,
        "language": LANGUAGE,
        "format": SOURCE_FORMAT,
        "source_file": pdf_path.name,
        "ingested_at": ingested_at.isoformat(),
        "kb_version": build_kb_version(ingested_at),
    }


def save_artifacts(
    text: str,
    metadata: dict[str, str],
    raw_dir: Path = RAW_DIR,
) -> dict[str, Path]:
    try:
        raw_dir.mkdir(parents=True, exist_ok=True)

        text_path = raw_dir / TEXT_FILENAME
        metadata_path = raw_dir / METADATA_FILENAME

        text_path.write_text(text, encoding="utf-8")
        metadata_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise RegulationIngestError(
            f"Failed to write regulation files to {raw_dir}: {exc}"
        ) from exc

    return {
        "text": text_path,
        "metadata": metadata_path,
    }


def resolve_pdf_path(
    pdf_path: Path | None,
    raw_dir: Path = RAW_DIR,
) -> Path:
    if pdf_path is not None:
        resolved = pdf_path.expanduser().resolve()
        if not resolved.is_file():
            raise RegulationIngestError(f"PDF file not found: {resolved}")
        return resolved

    default_path = raw_dir / PDF_FILENAME
    if default_path.is_file():
        return default_path

    raise RegulationIngestError(
        "Official regulation PDF not found.\n\n"
        f"Place the EUR-Lex PDF at:\n"
        f"  {default_path.resolve()}\n\n"
        "Or run:\n"
        "  python -m app.kb.download_regulation --from-pdf path/to/regulation.pdf"
    )


def ensure_pdf_in_raw_dir(source_pdf: Path, raw_dir: Path = RAW_DIR) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    target_pdf = raw_dir / PDF_FILENAME

    if source_pdf.resolve() == target_pdf.resolve():
        return target_pdf

    try:
        shutil.copy2(source_pdf, target_pdf)
    except OSError as exc:
        raise RegulationIngestError(
            f"Failed to copy PDF to {target_pdf}: {exc}"
        ) from exc

    return target_pdf


def ingest_regulation_from_pdf(
    pdf_path: Path | None = None,
    raw_dir: Path = RAW_DIR,
) -> dict[str, str | Path]:
    """Extract text from the official PDF and write metadata."""
    ingested_at = datetime.now(UTC)
    source_pdf = resolve_pdf_path(pdf_path, raw_dir=raw_dir)
    stored_pdf = ensure_pdf_in_raw_dir(source_pdf, raw_dir=raw_dir)

    text = pdf_to_plain_text(stored_pdf)
    metadata = build_metadata(ingested_at, stored_pdf)
    paths = save_artifacts(text, metadata, raw_dir=raw_dir)

    result: dict[str, str | Path] = {
        **metadata,
        "pdf_path": stored_pdf,
        "text_path": paths["text"],
        "metadata_path": paths["metadata"],
    }
    if source_pdf.resolve() != stored_pdf.resolve():
        result["warning"] = f"Copied PDF from {source_pdf} to {stored_pdf}."
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ingest the EU AI Act regulation from an official PDF."
    )
    parser.add_argument(
        "--from-pdf",
        type=Path,
        default=None,
        help="Path to the official EUR-Lex PDF (default: raw/eu_ai_act_2024_1689.pdf)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        result = ingest_regulation_from_pdf(pdf_path=args.from_pdf)
    except RegulationIngestError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("EU AI Act regulation ingested successfully.")
    print(f"  PDF:      {result['pdf_path']}")
    print(f"  Text:     {result['text_path']}")
    print(f"  Metadata: {result['metadata_path']}")
    print(f"  KB version: {result['kb_version']}")
    if "warning" in result:
        print(f"  Note: {result['warning']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
