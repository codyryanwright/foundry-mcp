"""Deterministic eval fixtures verifying tool bounds, budgets, and glossary lookup."""

from __future__ import annotations

import pytest

from foundry_mcp.catalog import get_glossary_term_data, search_lessons_data
from foundry_mcp.models import ToolError
from foundry_mcp.tools.check_context_budget import evaluate_context_budget


@pytest.mark.parametrize(
    ("query", "course", "expected_module_id"),
    [
        ("budget", "learn-ai-workflows", "customization-budget"),
        ("scoped", "learn-ai-workflows", "scoped-rules"),
        ("stateless", "learn-mcps", "protocol"),
        ("guardrails", "learn-mcps", "cloud-guardrails"),
    ],
)
def test_search_eval_matrix(query: str, course: str, expected_module_id: str) -> None:
    total, items = search_lessons_data(query=query, course=course, limit=5, offset=0)
    assert total >= 1
    assert any(item.id == expected_module_id for item in items)


def test_budget_eval_flags_bloated_root_agents_md() -> None:
    report = evaluate_context_budget(
        [
            {"path": "AGENTS.md", "lines": 180},
            {"path": ".agents/rules/tools-safety.md", "lines": 15},
        ]
    )
    assert report.status == "warn"
    assert report.items[0].warning is not None
    assert report.items[1].warning is None


def test_budget_eval_passes_lean_root_agents_md() -> None:
    report = evaluate_context_budget([{"path": "AGENTS.md", "lines": 32}])
    assert report.status == "pass"
    assert report.estimated_tokens == 384


def test_glossary_eval_blocks_path_traversal() -> None:
    with pytest.raises(ToolError) as exc_info:
        get_glossary_term_data("../etc/passwd")
    assert exc_info.value.code == "INVALID_SLUG"
