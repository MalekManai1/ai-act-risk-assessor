"""Load and validate the local EU AI Act raw source (PDF → TXT).

Usage:
    python -m app.kb.raw_source_loader

The official regulation text must be available at:
    backend/app/kb/raw/eu_ai_act_2024_1689.txt
"""

from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

TITLE = "Regulation (EU) 2024/1689 — Artificial Intelligence Act"
SOURCE = "EUR-Lex"
SOURCE_TYPE = "PDF converted to TXT"
SOURCE_URL = (
    "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202401689"
)
CELEX_ID = "32024R1689"
LANGUAGE = "EN"

KB_DIR = Path(__file__).parent
RAW_DIR = KB_DIR / "raw"
TXT_FILENAME = "eu_ai_act_2024_1689.txt"
PDF_FILENAME = "eu_ai_act_2024_1689.pdf"
METADATA_FILENAME = "source_metadata.json"

LOCAL_TXT_PATH = f"backend/app/kb/raw/{TXT_FILENAME}"
LOCAL_PDF_PATH = f"backend/app/kb/raw/{PDF_FILENAME}"

TXT_FILE_MISSING_MESSAGE = (
    "Raw AI Act TXT file not found. Please place the converted regulation text at "
    "backend/app/kb/raw/eu_ai_act_2024_1689.txt"
)

# Flexible markers — normalized matching tolerates PDF-to-TXT spacing differences.
REQUIRED_MARKERS: tuple[tuple[str, str], ...] = (
    ("regulation (eu) 2024/1689", "Regulation (EU) 2024/1689"),
    ("artificial intelligence", "artificial intelligence"),
    ("article 5", "Article 5"),
    ("article 6", "Article 6"),
    ("annex iii", "Annex III"),
)


def _normalize_text(text: str) -> str:
    collapsed = re.sub(r"\s+", " ", text.lower())
    return collapsed.strip()


def build_kb_version(prepared_at: datetime) -> str:
    return f"eu-ai-act-2024-1689-EN-{prepared_at.strftime('%Y-%m-%d')}"


def get_raw_source_paths(raw_dir: Path = RAW_DIR) -> dict[str, str | bool]:
    txt_path = raw_dir / TXT_FILENAME
    pdf_path = raw_dir / PDF_FILENAME
    metadata_path = raw_dir / METADATA_FILENAME

    return {
        "txt_path": str(txt_path),
        "pdf_path": str(pdf_path),
        "metadata_path": str(metadata_path),
        "local_txt_path": LOCAL_TXT_PATH,
        "local_pdf_path": LOCAL_PDF_PATH,
        "txt_exists": txt_path.is_file(),
        "pdf_exists": pdf_path.is_file(),
        "metadata_exists": metadata_path.is_file(),
    }


def load_raw_regulation_text(raw_dir: Path = RAW_DIR) -> str:
    txt_path = raw_dir / TXT_FILENAME
    if not txt_path.is_file():
        raise FileNotFoundError(TXT_FILE_MISSING_MESSAGE)

    try:
        text = txt_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise OSError(f"Failed to read raw regulation text from {txt_path}: {exc}") from exc

    if not text.strip():
        raise ValueError(f"Raw regulation text file is empty: {txt_path}")

    return text


def validate_raw_regulation_text(text: str) -> bool:
    normalized = _normalize_text(text)
    if not normalized:
        return False
    return all(marker in normalized for marker, _ in REQUIRED_MARKERS)


def missing_markers(text: str) -> list[str]:
    normalized = _normalize_text(text)
    return [label for marker, label in REQUIRED_MARKERS if marker not in normalized]


def create_or_update_source_metadata(
    raw_dir: Path = RAW_DIR,
    prepared_at: datetime | None = None,
) -> dict[str, str]:
    timestamp = prepared_at or datetime.now(UTC)

    metadata = {
        "title": TITLE,
        "source": SOURCE,
        "source_type": SOURCE_TYPE,
        "source_url": SOURCE_URL,
        "celex_id": CELEX_ID,
        "language": LANGUAGE,
        "local_txt_path": LOCAL_TXT_PATH,
        "local_pdf_path": LOCAL_PDF_PATH,
        "prepared_at": timestamp.isoformat(),
        "kb_version": build_kb_version(timestamp),
    }

    metadata_path = raw_dir / METADATA_FILENAME
    try:
        raw_dir.mkdir(parents=True, exist_ok=True)
        metadata_path.write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    except OSError as exc:
        raise OSError(f"Failed to write source metadata to {metadata_path}: {exc}") from exc

    return {**metadata, "metadata_path": str(metadata_path)}


def prepare_raw_source(raw_dir: Path = RAW_DIR) -> dict[str, str]:
    """Load TXT, validate markers, and write metadata."""
    text = load_raw_regulation_text(raw_dir=raw_dir)

    if not validate_raw_regulation_text(text):
        missing = ", ".join(missing_markers(text))
        raise ValueError(
            "Raw regulation text failed validation. Missing expected markers: "
            f"{missing}"
        )

    return create_or_update_source_metadata(raw_dir=raw_dir)


def main() -> int:
    try:
        metadata = prepare_raw_source()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("Raw AI Act source validated and metadata updated.")
    print(f"  TXT:      {get_raw_source_paths()['local_txt_path']}")
    print(f"  Metadata: {metadata['metadata_path']}")
    print(f"  KB version: {metadata['kb_version']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
