"""Load and query the deterministic AI Act obligations graph.

Obligation mapping is a JSON lookup — no LLM, no RAG, no probabilistic inference.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.schemas.obligation import Obligation

GRAPH_PATH = Path(__file__).parent / "obligations_graph.json"

VALID_RISK_TIERS: frozenset[str] = frozenset(
    {
        "prohibited",
        "high-risk",
        "limited-risk",
        "minimal-risk",
        "gpai",
    }
)

REQUIRED_GRAPH_KEYS: frozenset[str] = frozenset({"version", "source", "risk_tiers"})

REQUIRED_TIER_SECTION_KEYS: frozenset[str] = frozenset(
    {"default_obligations", "optional_recommendations"}
)

REQUIRED_OBLIGATION_KEYS: frozenset[str] = frozenset(
    {
        "article",
        "title",
        "risk_tier",
        "required_evidence",
        "severity",
        "source",
    }
)


def load_obligations_graph(graph_path: Path = GRAPH_PATH) -> dict[str, Any]:
    """Load the obligations graph JSON from disk."""
    if not graph_path.is_file():
        raise FileNotFoundError(f"Obligations graph not found: {graph_path}")

    try:
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in obligations graph: {graph_path}") from exc
    except OSError as exc:
        raise OSError(f"Failed to read obligations graph from {graph_path}: {exc}") from exc

    if not isinstance(graph, dict):
        raise ValueError("Obligations graph root must be a JSON object")

    return graph


def _validate_obligation_entry(
    entry: Any,
    *,
    context: str,
) -> None:
    if not isinstance(entry, dict):
        raise ValueError(f"{context}: obligation entry must be an object")

    missing = REQUIRED_OBLIGATION_KEYS - entry.keys()
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(f"{context}: missing required obligation fields: {missing_list}")

    if not isinstance(entry["required_evidence"], list):
        raise ValueError(f"{context}: required_evidence must be a list")

    if entry["risk_tier"] not in VALID_RISK_TIERS:
        raise ValueError(
            f"{context}: invalid obligation risk_tier '{entry['risk_tier']}'. "
            f"Expected one of: {', '.join(sorted(VALID_RISK_TIERS))}"
        )

    try:
        Obligation.model_validate(entry)
    except ValidationError as exc:
        raise ValueError(f"{context}: obligation failed schema validation: {exc}") from exc


def _validate_obligation_list(entries: Any, *, context: str) -> None:
    if not isinstance(entries, list):
        raise ValueError(f"{context}: must be a list")

    for index, entry in enumerate(entries):
        _validate_obligation_entry(entry, context=f"{context}[{index}]")


def _validate_domain_obligations(domain_obligations: Any, *, tier: str) -> None:
    if not isinstance(domain_obligations, dict):
        raise ValueError(f"Risk tier '{tier}': domain_obligations must be an object")

    for domain_key, domain_entry in domain_obligations.items():
        context = f"Risk tier '{tier}'.domain_obligations['{domain_key}']"
        if not isinstance(domain_entry, dict):
            raise ValueError(f"{context}: must be an object")

        additional = domain_entry.get("additional_obligations")
        if additional is None:
            raise ValueError(f"{context}: missing additional_obligations list")

        _validate_obligation_list(
            additional,
            context=f"{context}.additional_obligations",
        )


def validate_graph_schema(graph: dict[str, Any]) -> bool:
    """Validate obligations graph structure and obligation entries.

    Returns True when valid. Raises ValueError with a clear message when invalid.
    """
    if not isinstance(graph, dict):
        raise ValueError("Graph must be a dictionary")

    missing_graph_keys = REQUIRED_GRAPH_KEYS - graph.keys()
    if missing_graph_keys:
        missing_list = ", ".join(sorted(missing_graph_keys))
        raise ValueError(f"Graph missing required top-level keys: {missing_list}")

    risk_tiers = graph["risk_tiers"]
    if not isinstance(risk_tiers, list):
        raise ValueError("Graph field 'risk_tiers' must be a list")

    declared_tiers = set(risk_tiers)
    if declared_tiers != VALID_RISK_TIERS:
        raise ValueError(
            "Graph field 'risk_tiers' must declare exactly: "
            f"{', '.join(sorted(VALID_RISK_TIERS))}"
        )

    for tier in VALID_RISK_TIERS:
        tier_section = graph.get(tier)
        if not isinstance(tier_section, dict):
            raise ValueError(f"Risk tier '{tier}': section must be an object")

        missing_section_keys = REQUIRED_TIER_SECTION_KEYS - tier_section.keys()
        if missing_section_keys:
            missing_list = ", ".join(sorted(missing_section_keys))
            raise ValueError(
                f"Risk tier '{tier}': missing required section keys: {missing_list}"
            )

        _validate_obligation_list(
            tier_section["default_obligations"],
            context=f"Risk tier '{tier}'.default_obligations",
        )
        _validate_obligation_list(
            tier_section["optional_recommendations"],
            context=f"Risk tier '{tier}'.optional_recommendations",
        )

        if "domain_obligations" in tier_section:
            _validate_domain_obligations(
                tier_section["domain_obligations"],
                tier=tier,
            )

    return True


def _parse_obligations(entries: list[dict[str, Any]]) -> list[Obligation]:
    return [Obligation.model_validate(entry) for entry in entries]


def _merge_obligations(
    base: list[Obligation],
    additional: list[Obligation],
) -> list[Obligation]:
    """Merge obligations, deduplicating by article + title."""
    seen: set[tuple[str, str]] = set()
    merged: list[Obligation] = []

    for obligation in [*base, *additional]:
        key = (obligation.article, obligation.title)
        if key in seen:
            continue
        seen.add(key)
        merged.append(obligation)

    return merged


def get_obligations_for_risk(
    risk_tier: str,
    domain: str | None = None,
    *,
    graph: dict[str, Any] | None = None,
) -> list[Obligation]:
    """Return mandatory obligations for a risk tier (and optional Annex III domain).

    Only ``default_obligations`` are returned. Optional recommendations and
    domain-specific additions for high-risk are merged when ``domain`` is set.
    """
    normalized_tier = risk_tier.strip()
    if normalized_tier not in VALID_RISK_TIERS:
        raise ValueError(
            f"Unknown risk tier '{risk_tier}'. "
            f"Expected one of: {', '.join(sorted(VALID_RISK_TIERS))}"
        )

    loaded_graph = graph if graph is not None else load_obligations_graph()
    validate_graph_schema(loaded_graph)

    tier_section = loaded_graph[normalized_tier]
    obligations = _parse_obligations(tier_section["default_obligations"])

    if domain is not None:
        normalized_domain = domain.strip().lower()
        if not normalized_domain:
            raise ValueError("Domain must be a non-empty string when provided")

        if normalized_tier != "high-risk":
            raise ValueError(
                f"Domain-specific obligations are only supported for 'high-risk', "
                f"not '{normalized_tier}'"
            )

        domain_obligations = tier_section.get("domain_obligations")
        if not isinstance(domain_obligations, dict):
            raise ValueError(
                "High-risk tier is missing domain_obligations configuration"
            )

        domain_entry = domain_obligations.get(normalized_domain)
        if domain_entry is None:
            known_domains = ", ".join(sorted(domain_obligations))
            raise ValueError(
                f"Unknown Annex III domain '{domain}'. "
                f"Known domains: {known_domains}"
            )

        additional_entries = domain_entry.get("additional_obligations", [])
        additional = _parse_obligations(additional_entries)
        obligations = _merge_obligations(obligations, additional)

    return obligations
