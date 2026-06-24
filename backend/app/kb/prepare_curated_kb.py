"""Prepare curated decision-critical AI Act Markdown articles from the local raw TXT.

Usage:
    python -m app.kb.prepare_curated_kb
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from app.kb.raw_source_loader import (
    CELEX_ID,
    RAW_DIR,
    SOURCE_URL,
    build_kb_version,
    load_raw_regulation_text,
    prepare_raw_source,
)

KB_DIR = Path(__file__).parent
ARTICLES_DIR = KB_DIR / "ai_act_articles"
METADATA_PATH = RAW_DIR / "source_metadata.json"

SOURCE_REGULATION = "Regulation (EU) 2024/1689"

TODO_EXACT_TEXT = (
    "TODO: Insert verified exact text from EUR-Lex Regulation (EU) 2024/1689."
)

NOTES_AND_LIMITATIONS = """\
- This content is for **decision-support only**; it is **not legal advice**.
- **Final human review** is required before any classification or report use.
- **Exact legal text** in this file must be verified against the official EUR-Lex source.
- Automated extraction from PDF-converted TXT may contain formatting artefacts or errors."""

# PDF footer/header noise common in the converted TXT.
_NOISE_LINE_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(pattern)
    for pattern in (
        r"^OJ L,\s*\d",
        r"^ELI:\s*http",
        r"^\d+/\d+$",
        r"^EN$",
    )
)


@dataclass(frozen=True)
class CuratedSection:
    filename: str
    article: str
    title: str
    risk_tier: str
    section_type: str
    legal_summary: str
    relevance: str
    typical_evidence: str
    start_pattern: str
    end_pattern: str
    title_check: str
    min_chars: int = 200


CURATED_SECTIONS: tuple[CuratedSection, ...] = (
    CuratedSection(
        filename="article_5_prohibited_practices.md",
        article="Article 5",
        title="Prohibited AI practices",
        risk_tier="prohibited",
        section_type="classification",
        legal_summary=(
            "Lists AI practices that are prohibited in the Union, including manipulative "
            "techniques, exploitation of vulnerabilities, social scoring, certain predictive "
            "policing uses, untargeted facial scraping, workplace/education emotion inference, "
            "sensitive biometric categorisation, and restricted real-time remote biometric "
            "identification in public spaces for law enforcement."
        ),
        relevance=(
            "First gate in the assessment pipeline. If a described system matches a prohibited "
            "practice, the workflow should escalate for human review rather than proceed with "
            "standard high-risk mapping."
        ),
        typical_evidence=(
            "System purpose statements, use-case descriptions, biometric or emotion-inference "
            "features, law-enforcement deployment context, marketing materials, architecture "
            "diagrams, and DPIA or ethics documentation."
        ),
        start_pattern=r"\nArticle 5\nProhibited AI practices\n",
        end_pattern=r"\nCHAPTER III\n",
        title_check="prohibited ai practices",
        min_chars=500,
    ),
    CuratedSection(
        filename="article_6_high_risk.md",
        article="Article 6",
        title="Classification rules for high-risk AI systems",
        risk_tier="high-risk",
        section_type="classification",
        legal_summary=(
            "Defines when an AI system is high-risk: (1) safety-component or product "
            "integration under Annex I with third-party conformity assessment, or "
            "(2) use cases listed in Annex III. Provides derogation criteria, documentation "
            "obligations for non-high-risk claims, and Commission guideline powers."
        ),
        relevance=(
            "Core classification rule for determining whether Annex III mapping and "
            "Articles 9–15 obligations apply to the assessed system."
        ),
        typical_evidence=(
            "Annex III use-case mapping, product safety integration details, conformity "
            "assessment pathway, provider self-assessment documentation, and profiling "
            "functionality descriptions."
        ),
        start_pattern=r"\nArticle 6\nClassification rules for high-risk AI systems\n",
        end_pattern=r"\nArticle 7\n",
        title_check="classification rules for high-risk",
        min_chars=400,
    ),
    CuratedSection(
        filename="annex_iii_high_risk_areas.md",
        article="Annex III",
        title="High-risk AI systems referred to in Article 6(2)",
        risk_tier="high-risk",
        section_type="classification",
        legal_summary=(
            "Enumerates high-risk use-case areas: biometrics, critical infrastructure, "
            "education and vocational training, employment, essential services and benefits, "
            "law enforcement, migration/asylum/border control, and administration of justice "
            "and democratic processes."
        ),
        relevance=(
            "Deterministic mapping layer for Annex III domain classification during "
            "risk-tier assessment and obligation graph traversal."
        ),
        typical_evidence=(
            "Use-case statements, sector tags, user population, decision impact, HR/recruitment "
            "workflows, credit or benefits eligibility logic, and public-sector deployment "
            "descriptions."
        ),
        start_pattern=r"\nANNEX III\nHigh-risk AI systems referred to in Article 6\(2\)\n",
        end_pattern=r"\nANNEX IV\n",
        title_check="high-risk ai systems referred to in article 6",
        min_chars=400,
    ),
    CuratedSection(
        filename="article_50_transparency.md",
        article="Article 50",
        title="Transparency obligations for providers and deployers of certain AI systems",
        risk_tier="transparency",
        section_type="transparency",
        legal_summary=(
            "Sets transparency duties for AI interaction disclosure, marking of synthetic "
            "content, notification for emotion recognition and biometric categorisation, "
            "deep-fake disclosure, and public-interest AI-generated text disclosure, with "
            "limited exceptions."
        ),
        relevance=(
            "Applies to limited-risk and certain deployer-facing transparency scenarios "
            "even when full high-risk conformity requirements do not apply."
        ),
        typical_evidence=(
            "User-facing UX flows, synthetic media generation features, chatbot or copilot "
            "interfaces, labelling/watermarking design, deployer policies, and content "
            "publication workflows."
        ),
        start_pattern=(
            r"\nArticle 50\nTransparency obligations for providers and deployers of certain AI systems\n"
        ),
        end_pattern=r"\nCHAPTER V\n",
        title_check="transparency obligations",
        min_chars=400,
    ),
    CuratedSection(
        filename="chapter_v_gpai.md",
        article="Chapter V",
        title="General-purpose AI models",
        risk_tier="gpai",
        section_type="gpai",
        legal_summary=(
            "Covers GPAI model classification (including systemic risk), provider "
            "obligations under Articles 51–56, authorised representatives, copyright "
            "compliance, training-data summaries, and codes of practice."
        ),
        relevance=(
            "Needed when the assessed system is or embeds a general-purpose AI model, "
            "especially foundation models above capability thresholds or with systemic risk."
        ),
        typical_evidence=(
            "Model cards, training compute disclosures, open-weight release terms, "
            "downstream integration documentation, systemic-risk assessments, and "
            "GPAI provider contractual terms."
        ),
        start_pattern=r"\nCHAPTER V\nGENERAL-PURPOSE AI MODELS\n",
        end_pattern=r"\nCHAPTER VI\n",
        title_check="general-purpose ai models",
        min_chars=800,
    ),
    CuratedSection(
        filename="article_9_risk_management.md",
        article="Article 9",
        title="Risk management system",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Requires a documented, iterative risk management process across the high-risk "
            "AI lifecycle, covering identification, evaluation, mitigation, testing, and "
            "consideration of vulnerable groups."
        ),
        relevance="Maps to provider obligations for high-risk systems under Chapter III, Section 2.",
        typical_evidence=(
            "Risk management plan, hazard logs, test protocols, residual-risk acceptance "
            "records, and lifecycle review procedures."
        ),
        start_pattern=r"\nArticle 9\nRisk management system\n",
        end_pattern=r"\nArticle 10\n",
        title_check="risk management system",
    ),
    CuratedSection(
        filename="article_10_data_governance.md",
        article="Article 10",
        title="Data and data governance",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Sets quality and governance requirements for training, validation, and testing "
            "data, including relevance, representativeness, bias detection, and limited "
            "processing of special-category data for bias correction."
        ),
        relevance="Evidence gap analysis for data practices on high-risk AI systems.",
        typical_evidence=(
            "Dataset documentation, lineage records, bias testing reports, annotation "
            "guidelines, and data governance policies."
        ),
        start_pattern=r"\nArticle 10\nData and data governance\n",
        end_pattern=r"\nArticle 11\n",
        title_check="data and data governance",
    ),
    CuratedSection(
        filename="article_11_technical_documentation.md",
        article="Article 11",
        title="Technical documentation",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Requires technical documentation before market placement or service deployment, "
            "demonstrating compliance with Section 2 requirements and Annex IV minimum "
            "content."
        ),
        relevance="Supports conformity assessment and authority review for high-risk systems.",
        typical_evidence=(
            "Technical documentation package, Annex IV mapping, architecture descriptions, "
            "and conformity file index."
        ),
        start_pattern=r"\nArticle 11\nTechnical documentation\n",
        end_pattern=r"\nArticle 12\n",
        title_check="technical documentation",
    ),
    CuratedSection(
        filename="article_12_record_keeping.md",
        article="Article 12",
        title="Record-keeping",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Requires automatic logging over the system lifetime with event types relevant to "
            "risk monitoring, post-market surveillance, and certain Annex III biometric use "
            "cases."
        ),
        relevance="Logging and traceability checks during gap analysis for high-risk systems.",
        typical_evidence=(
            "Logging design, retention policy, audit trail samples, and deployer log-access "
            "mechanisms."
        ),
        start_pattern=r"\nArticle 12\nRecord-keeping\n",
        end_pattern=r"\nArticle 13\n",
        title_check="record-keeping",
    ),
    CuratedSection(
        filename="article_13_transparency_users.md",
        article="Article 13",
        title="Transparency and provision of information to deployers",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Requires sufficient transparency for deployers to interpret outputs, plus "
            "instructions for use covering capabilities, limitations, human oversight, and "
            "maintenance."
        ),
        relevance="Deployer-facing transparency obligations distinct from Article 50 limited-risk duties.",
        typical_evidence=(
            "Instructions for use, model limitation statements, performance metrics disclosure, "
            "and deployer onboarding materials."
        ),
        start_pattern=r"\nArticle 13\nTransparency and provision of information to deployers\n",
        end_pattern=r"\nArticle 14\n",
        title_check="transparency and provision of information",
    ),
    CuratedSection(
        filename="article_14_human_oversight.md",
        article="Article 14",
        title="Human oversight",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Requires human oversight measures during use, including override/stop capability, "
            "automation-bias mitigation, and additional verification for certain biometric "
            "identification systems."
        ),
        relevance="Human-in-the-loop design review for high-risk decision-support or automation systems.",
        typical_evidence=(
            "HMI design, override/stop controls, operator training materials, and "
            "operational procedures for human review."
        ),
        start_pattern=r"\nArticle 14\nHuman oversight\n",
        end_pattern=r"\nArticle 15\n",
        title_check="human oversight",
    ),
    CuratedSection(
        filename="article_15_accuracy_robustness_cybersecurity.md",
        article="Article 15",
        title="Accuracy, robustness and cybersecurity",
        risk_tier="high-risk",
        section_type="obligation",
        legal_summary=(
            "Requires appropriate accuracy, robustness, and cybersecurity across the lifecycle, "
            "including declared metrics, resilience to faults, feedback-loop mitigation, and "
            "protection against adversarial manipulation."
        ),
        relevance="Technical robustness and security gap analysis for high-risk AI systems.",
        typical_evidence=(
            "Accuracy benchmarks, robustness test results, cybersecurity assessments, and "
            "adversarial testing reports."
        ),
        start_pattern=r"\nArticle 15\nAccuracy, robustness and cybersecurity\n",
        end_pattern=r"\nSECTION 3\n",
        title_check="accuracy, robustness and cybersecurity",
    ),
    CuratedSection(
        filename="article_113_entry_into_force_and_application.md",
        article="Article 113",
        title="Entry into force and application",
        risk_tier="timeline",
        section_type="timeline",
        legal_summary=(
            "Sets application dates: general application from 2 August 2026; Chapters I–II from "
            "2 February 2025; parts of Chapter III Section 4, Chapter V, VII, XII and Article 78 "
            "from 2 August 2025; Article 6(1) obligations from 2 August 2027."
        ),
        relevance=(
            "Timeline context for report disclaimers, phased obligation applicability, and "
            "regulatory uncertainty notes (e.g. Digital Omnibus proposals)."
        ),
        typical_evidence=(
            "Deployment dates, go-live plans, contract timelines, and product roadmap "
            "documentation."
        ),
        start_pattern=r"\nArticle 113\nEntry into force and application\n",
        end_pattern=r"\nANNEX I\n",
        title_check="entry into force and application",
        min_chars=150,
    ),
)


def get_kb_version(raw_dir: Path = RAW_DIR) -> str:
    metadata_path = raw_dir / METADATA_PATH.name
    if metadata_path.is_file():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            version = metadata.get("kb_version")
            if isinstance(version, str) and version.strip():
                return version.strip()
        except (OSError, json.JSONDecodeError):
            pass
    return build_kb_version()


def _clean_extracted_text(text: str) -> str:
    cleaned_lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append("")
            continue
        if any(pattern.match(stripped) for pattern in _NOISE_LINE_PATTERNS):
            continue
        cleaned_lines.append(line.rstrip())

    collapsed: list[str] = []
    previous_blank = False
    for line in cleaned_lines:
        is_blank = not line.strip()
        if is_blank and previous_blank:
            continue
        collapsed.append(line)
        previous_blank = is_blank

    return "\n".join(collapsed).strip()


def extract_section_text(text: str, section: CuratedSection) -> str | None:
    """Conservatively extract a section between known markers."""
    start_match = re.search(section.start_pattern, text)
    if not start_match:
        return None

    start_pos = start_match.start()
    remainder = text[start_match.end() :]
    end_match = re.search(section.end_pattern, remainder)
    end_pos = start_match.end() + end_match.start() if end_match else len(text)

    extracted = _clean_extracted_text(text[start_pos:end_pos])
    if len(extracted) < section.min_chars:
        return None

    header_sample = re.sub(r"\s+", " ", extracted[:600].lower())
    if section.title_check.lower() not in header_sample:
        return None

    return extracted


def _yaml_escape(value: str) -> str:
    return value.replace('"', '\\"')


def build_markdown(
    section: CuratedSection,
    *,
    kb_version: str,
    extracted_text: str | None,
) -> str:
    if extracted_text:
        exact_text_block = (
            "## Exact legal text\n"
            "[Extracted text from local TXT. Must be reviewed.]\n\n"
            f"{extracted_text}\n"
        )
    else:
        exact_text_block = f"## Exact legal text\n{TODO_EXACT_TEXT}\n"

    return f"""---
article: "{_yaml_escape(section.article)}"
title: "{_yaml_escape(section.title)}"
risk_tier: "{_yaml_escape(section.risk_tier)}"
type: "{_yaml_escape(section.section_type)}"
source: "{SOURCE_REGULATION}"
source_url: "{SOURCE_URL}"
celex_id: "{CELEX_ID}"
kb_version: "{_yaml_escape(kb_version)}"
---

## Legal content summary

{section.legal_summary}

{exact_text_block}
## Relevance for assessment

{section.relevance}

## Typical evidence

{section.typical_evidence}

## Notes and limitations

{NOTES_AND_LIMITATIONS}
"""


def prepare_curated_kb(
    *,
    raw_dir: Path = RAW_DIR,
    articles_dir: Path = ARTICLES_DIR,
) -> dict[str, object]:
    """Load raw TXT, extract sections, and write curated Markdown files."""
    text = load_raw_regulation_text(raw_dir=raw_dir)
    kb_version = get_kb_version(raw_dir=raw_dir)

    articles_dir.mkdir(parents=True, exist_ok=True)

    extracted: list[str] = []
    scaffolded: list[str] = []

    for section in CURATED_SECTIONS:
        section_text = extract_section_text(text, section)
        if section_text:
            extracted.append(section.filename)
        else:
            scaffolded.append(section.filename)

        output_path = articles_dir / section.filename
        markdown = build_markdown(section, kb_version=kb_version, extracted_text=section_text)
        try:
            output_path.write_text(markdown, encoding="utf-8")
        except OSError as exc:
            raise OSError(f"Failed to write curated article to {output_path}: {exc}") from exc

    return {
        "articles_dir": str(articles_dir),
        "kb_version": kb_version,
        "files_written": len(CURATED_SECTIONS),
        "extracted": extracted,
        "scaffolded": scaffolded,
    }


def main() -> int:
    try:
        prepare_raw_source()
        result = prepare_curated_kb()
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    extracted = result["extracted"]
    scaffolded = result["scaffolded"]

    print("Curated AI Act decision KB prepared.")
    print(f"  Output:     {result['articles_dir']}")
    print(f"  KB version: {result['kb_version']}")
    print(f"  Files:      {result['files_written']}")
    print(f"  Extracted:  {len(extracted)}")
    print(f"  Scaffolded: {len(scaffolded)}")
    if scaffolded:
        print("  TODO text verification needed for:")
        for name in scaffolded:
            print(f"    - {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
