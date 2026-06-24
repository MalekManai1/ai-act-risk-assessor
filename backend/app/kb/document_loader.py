"""Load and chunk curated AI Act Markdown articles for vector indexing.

Only files under ``ai_act_articles/`` are loaded. The raw regulation TXT is never indexed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

KB_DIR = Path(__file__).parent
ARTICLES_DIR = KB_DIR / "ai_act_articles"

REQUIRED_METADATA_FIELDS: tuple[str, ...] = (
    "article",
    "title",
    "risk_tier",
    "type",
    "source",
    "source_url",
    "celex_id",
    "kb_version",
)

FRONTMATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
SECTION_HEADING_PATTERN = re.compile(r"^## (.+)$", re.MULTILINE)

MAX_CHUNK_CHARS = 1000
CHUNK_OVERLAP_CHARS = 100


@dataclass(frozen=True)
class CuratedDocument:
    source_file: str
    metadata: dict[str, str]
    body: str


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    content: str
    metadata: dict[str, str] = field(default_factory=dict)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "section"


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_PATTERN.match(text)
    if not match:
        raise ValueError("Missing YAML frontmatter delimited by ---")

    frontmatter: dict[str, str] = {}
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        frontmatter[key.strip()] = value.strip().strip('"').strip("'")

    body = text[match.end() :].lstrip("\n")
    return frontmatter, body


def _validate_metadata(path: Path, metadata: dict[str, str]) -> dict[str, str]:
    missing = [key for key in REQUIRED_METADATA_FIELDS if not metadata.get(key)]
    if missing:
        missing_list = ", ".join(missing)
        raise ValueError(
            f"Curated KB file '{path.name}' is missing required metadata fields: {missing_list}"
        )
    return {key: metadata[key] for key in REQUIRED_METADATA_FIELDS}


def _split_long_section(heading: str, section_body: str) -> list[str]:
    prefix = f"## {heading}\n"
    full_text = f"{prefix}{section_body.strip()}"
    if len(full_text) <= MAX_CHUNK_CHARS:
        return [full_text]

    paragraphs = [paragraph.strip() for paragraph in section_body.split("\n\n") if paragraph.strip()]
    if not paragraphs:
        return [full_text[:MAX_CHUNK_CHARS]]

    parts: list[str] = []
    current = prefix

    for paragraph in paragraphs:
        candidate = f"{current}{paragraph}\n\n"
        if len(candidate) <= MAX_CHUNK_CHARS:
            current = candidate
            continue

        if current.strip() != prefix.strip():
            parts.append(current.rstrip())
            overlap = current[-CHUNK_OVERLAP_CHARS:] if len(current) > CHUNK_OVERLAP_CHARS else ""
            current = f"{prefix}{overlap}{paragraph}\n\n"
        else:
            for index in range(0, len(paragraph), MAX_CHUNK_CHARS - len(prefix)):
                slice_text = paragraph[index : index + MAX_CHUNK_CHARS - len(prefix)]
                parts.append(f"{prefix}{slice_text}")
            current = prefix

    if current.strip() != prefix.strip():
        parts.append(current.rstrip())

    return parts or [full_text[:MAX_CHUNK_CHARS]]


def parse_markdown_document(path: Path) -> CuratedDocument:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise OSError(f"Failed to read curated KB file '{path}': {exc}") from exc

    metadata, body = _parse_frontmatter(text)
    validated_metadata = _validate_metadata(path, metadata)

    return CuratedDocument(
        source_file=path.name,
        metadata=validated_metadata,
        body=body,
    )


def chunk_document(document: CuratedDocument) -> list[DocumentChunk]:
    headings = list(SECTION_HEADING_PATTERN.finditer(document.body))
    if not headings:
        return [
            DocumentChunk(
                chunk_id=f"{document.source_file}#body",
                content=document.body.strip(),
                metadata=_chunk_metadata(document, section="body", part=1),
            )
        ]

    chunks: list[DocumentChunk] = []
    for index, match in enumerate(headings):
        heading = match.group(1).strip()
        start = match.end()
        end = headings[index + 1].start() if index + 1 < len(headings) else len(document.body)
        section_body = document.body[start:end].strip()
        section_parts = _split_long_section(heading, section_body)

        section_slug = _slugify(heading)
        for part_number, part_content in enumerate(section_parts, start=1):
            chunk_id = f"{document.source_file}#{section_slug}#{part_number}"
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    content=part_content,
                    metadata=_chunk_metadata(
                        document,
                        section=heading,
                        part=part_number,
                    ),
                )
            )

    return chunks


def _chunk_metadata(document: CuratedDocument, *, section: str, part: int) -> dict[str, str]:
    return {
        **document.metadata,
        "source_file": document.source_file,
        "section": section,
        "part": str(part),
    }


def load_curated_documents(articles_dir: Path = ARTICLES_DIR) -> list[CuratedDocument]:
    if not articles_dir.is_dir():
        raise FileNotFoundError(
            f"Curated KB directory not found: {articles_dir}. "
            "Run: python -m app.kb.prepare_curated_kb"
        )

    markdown_files = sorted(articles_dir.glob("*.md"))
    if not markdown_files:
        raise ValueError(f"No Markdown files found in curated KB directory: {articles_dir}")

    return [parse_markdown_document(path) for path in markdown_files]


def load_curated_chunks(articles_dir: Path = ARTICLES_DIR) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    for document in load_curated_documents(articles_dir=articles_dir):
        chunks.extend(chunk_document(document))
    return chunks
