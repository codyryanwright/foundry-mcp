"""Step 01: Minimal read-only stdio MCP server for Learn AI-DLC."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "foundry-catalog.json"

mcp = FastMCP("foundry-mcp")


def _load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))  # type: ignore[no-any-return]


@mcp.resource("curriculum://courses")
def list_courses() -> str:
    """Return the Learn AI-DLC series catalog."""
    catalog = _load_catalog()
    return json.dumps(catalog["series"], indent=2)


@mcp.tool()
def search_lessons(query: str) -> list[dict[str, str]]:
    """Search lessons across all exported Learn AI-DLC courses."""
    needle = query.strip().lower()
    catalog = _load_catalog()
    hits: list[dict[str, str]] = []
    for course_id, course_data in catalog["courses"].items():
        for module in course_data["modules"]:
            haystack = f"{module['title']} {module['shortTitle']} {module['headline']}".lower()
            if needle in haystack:
                hits.append(
                    {
                        "course": course_id,
                        "id": module["id"],
                        "title": module["title"],
                        "route": module["route"],
                    }
                )
    return hits


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
