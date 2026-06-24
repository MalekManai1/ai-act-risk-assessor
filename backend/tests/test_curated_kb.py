"""Tests for curated AI Act decision knowledge base preparation."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.kb.prepare_curated_kb import (
    ARTICLES_DIR,
    CURATED_SECTIONS,
    NOTES_AND_LIMITATIONS,
    build_markdown,
    extract_section_text,
    prepare_curated_kb,
)
from app.kb.raw_source_loader import CELEX_ID, SOURCE_URL, TXT_FILENAME

REQUIRED_FRONTMATTER_KEYS = (
    "article",
    "title",
    "type",
    "source",
    "source_url",
    "celex_id",
    "kb_version",
)

REQUIRED_SECTION_HEADERS = (
    "## Legal content summary",
    "## Exact legal text",
    "## Relevance for assessment",
    "## Typical evidence",
    "## Notes and limitations",
)

FRONTMATTER_PATTERN = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def _parse_frontmatter(content: str) -> dict[str, str]:
    match = FRONTMATTER_PATTERN.match(content)
    assert match, "YAML frontmatter not found"
    frontmatter: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        frontmatter[key.strip()] = value.strip().strip('"')
    return frontmatter


@pytest.fixture(scope="module")
def curated_articles_dir() -> Path:
    prepare_curated_kb()
    return ARTICLES_DIR


def test_all_curated_markdown_files_exist(curated_articles_dir: Path) -> None:
    for section in CURATED_SECTIONS:
        path = curated_articles_dir / section.filename
        assert path.is_file(), f"Missing curated file: {section.filename}"


def test_each_file_has_yaml_frontmatter(curated_articles_dir: Path) -> None:
    for section in CURATED_SECTIONS:
        content = (curated_articles_dir / section.filename).read_text(encoding="utf-8")
        assert content.startswith("---\n"), f"{section.filename} missing frontmatter opener"
        assert "\n---\n" in content[4:], f"{section.filename} missing frontmatter closer"


@pytest.mark.parametrize("key", REQUIRED_FRONTMATTER_KEYS)
def test_each_file_has_required_frontmatter_metadata(
    curated_articles_dir: Path,
    key: str,
) -> None:
    for section in CURATED_SECTIONS:
        content = (curated_articles_dir / section.filename).read_text(encoding="utf-8")
        frontmatter = _parse_frontmatter(content)
        assert key in frontmatter, f"{section.filename} missing frontmatter key: {key}"
        assert frontmatter[key], f"{section.filename} has empty frontmatter key: {key}"


def test_frontmatter_source_metadata_values(curated_articles_dir: Path) -> None:
    for section in CURATED_SECTIONS:
        content = (curated_articles_dir / section.filename).read_text(encoding="utf-8")
        frontmatter = _parse_frontmatter(content)
        assert frontmatter["source"] == "Regulation (EU) 2024/1689"
        assert frontmatter["source_url"] == SOURCE_URL
        assert frontmatter["celex_id"] == CELEX_ID
        assert frontmatter["type"] == section.section_type
        assert frontmatter["article"] == section.article
        assert frontmatter["title"] == section.title


@pytest.mark.parametrize("header", REQUIRED_SECTION_HEADERS)
def test_each_file_contains_required_sections(
    curated_articles_dir: Path,
    header: str,
) -> None:
    for section in CURATED_SECTIONS:
        content = (curated_articles_dir / section.filename).read_text(encoding="utf-8")
        assert header in content, f"{section.filename} missing section: {header}"


def test_each_file_includes_decision_support_disclaimer(curated_articles_dir: Path) -> None:
    for section in CURATED_SECTIONS:
        content = (curated_articles_dir / section.filename).read_text(encoding="utf-8")
        lowered = content.lower()
        assert "decision-support" in lowered, f"{section.filename} missing decision-support language"
        assert "not legal advice" in lowered, f"{section.filename} missing not legal advice language"


def test_build_markdown_scaffold_when_extraction_missing() -> None:
    section = CURATED_SECTIONS[0]
    markdown = build_markdown(section, kb_version="test-version", extracted_text=None)
    assert "TODO: Insert verified exact text" in markdown
    assert NOTES_AND_LIMITATIONS in markdown


def test_extract_section_text_fails_for_unrelated_source(tmp_path) -> None:
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    (raw_dir / TXT_FILENAME).write_text("Unrelated document without article markers.", encoding="utf-8")

    section = CURATED_SECTIONS[0]
    text = (raw_dir / TXT_FILENAME).read_text(encoding="utf-8")
    assert extract_section_text(text, section) is None
