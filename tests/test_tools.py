"""Unit tests for foundry-mcp read-only catalog helpers."""

from __future__ import annotations

import pytest

from foundry_mcp.catalog import (
    allowed_courses,
    get_module_spec_data,
    search_lessons_data,
)
from foundry_mcp.models import ToolError


def test_allowed_courses_contains_series_courses() -> None:
    courses = allowed_courses()
    assert "learn-mcps" in courses
    assert "learn-ai-workflows" in courses


def test_search_lessons_finds_matching_modules() -> None:
    total, items = search_lessons_data("hooks", course="learn-ai-workflows")
    assert total >= 1
    assert any(item.id == "deterministic-hooks" for item in items)


def test_search_lessons_rejects_empty_query() -> None:
    with pytest.raises(ToolError) as exc_info:
        search_lessons_data("   ")
    assert exc_info.value.code == "EMPTY_QUERY"


def test_get_module_spec_returns_typed_contract() -> None:
    spec = get_module_spec_data("learn-ai-workflows", "customization-budget")
    assert spec.index_label == "01"
    assert spec.estimated_minutes >= 1


def test_get_module_spec_rejects_unknown_course() -> None:
    with pytest.raises(ToolError) as exc_info:
        get_module_spec_data("unknown-course", "intro")
    assert exc_info.value.code == "UNKNOWN_COURSE"
