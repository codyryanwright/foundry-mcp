"""Read-only loader and typed lookup helpers for data/foundry-catalog.json."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from foundry_mcp.models import LessonSummary, ModuleSpec, ToolError

CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "foundry-catalog.json"


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, Any]:
    """Load the static catalog snapshot once per process."""
    if not CATALOG_PATH.exists():
        raise ToolError("CATALOG_MISSING", f"Catalog file not found: {CATALOG_PATH.name}")
    raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, dict) or "courses" not in raw:
        raise ToolError("CATALOG_INVALID", "Catalog snapshot is missing expected 'courses' key.")
    return raw


def allowed_courses() -> tuple[str, ...]:
    """Return sorted course identifiers present in the catalog."""
    catalog = load_catalog()
    return tuple(sorted(catalog["courses"].keys()))


def search_lessons_data(
    query: str,
    course: str | None = None,
    limit: int = 10,
    offset: int = 0,
) -> tuple[int, list[LessonSummary]]:
    """Search lessons deterministically across allowed courses."""
    needle = query.strip().lower()
    if not needle:
        raise ToolError("EMPTY_QUERY", "Search query must not be empty.")

    courses = load_catalog()["courses"]
    if course is not None:
        if course not in courses:
            valid = ", ".join(allowed_courses())
            raise ToolError("UNKNOWN_COURSE", f"Unknown course '{course}'. Valid values: {valid}")
        target_courses = [(course, courses[course])]
    else:
        target_courses = sorted(courses.items())

    matches: list[LessonSummary] = []
    for course_id, course_data in target_courses:
        for mod in course_data["modules"]:
            haystack = " ".join(
                [
                    mod["id"],
                    mod["title"],
                    mod["shortTitle"],
                    mod["headline"],
                    mod["bigPictureQuestion"],
                ]
            ).lower()
            if needle in haystack:
                matches.append(
                    LessonSummary(
                        course=course_id,
                        id=mod["id"],
                        index_label=mod["indexLabel"],
                        title=mod["title"],
                        route=mod["route"],
                        headline=mod["headline"],
                    )
                )

    total = len(matches)
    return total, matches[offset : offset + limit]


def get_module_spec_data(course: str, module_id: str) -> ModuleSpec:
    """Look up a single module specification using strict course/id allowlists."""
    courses = load_catalog()["courses"]
    if course not in courses:
        valid = ", ".join(allowed_courses())
        raise ToolError("UNKNOWN_COURSE", f"Unknown course '{course}'. Valid values: {valid}")

    for mod in courses[course]["modules"]:
        if mod["id"] == module_id:
            return ModuleSpec(
                course=course,
                id=mod["id"],
                index_label=mod["indexLabel"],
                title=mod["title"],
                short_title=mod["shortTitle"],
                route=mod["route"],
                group=mod["group"],
                estimated_minutes=mod["estimatedMinutes"],
                headline=mod["headline"],
                big_picture_question=mod["bigPictureQuestion"],
                primer_bullets=list(mod["primerBullets"]),
                how_it_fits=mod["howItFits"],
                key_term_ids=list(mod["keyTermIds"]),
                tier1_brief=mod["tier1Brief"],
                next_module_id=mod["nextModuleId"],
            )

    raise ToolError("UNKNOWN_MODULE", f"Module '{module_id}' not found in course '{course}'.")


def get_glossary_term_data(slug: str) -> dict[str, Any]:
    """Return the first matching glossary entry across courses."""
    normalized = slug.strip().lower()
    if not normalized or "/" in normalized or ".." in normalized:
        raise ToolError("INVALID_SLUG", f"Invalid glossary term slug: '{slug}'.")

    for course_id, course_data in sorted(load_catalog()["courses"].items()):
        for term in course_data["glossary"]:
            if term["id"] == normalized:
                return {"course": course_id, **term}

    raise ToolError("UNKNOWN_TERM", f"Glossary term '{slug}' was not found.")
