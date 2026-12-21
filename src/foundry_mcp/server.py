"""Step 02: FastMCP server with Pydantic v2 contracts and read-only annotations."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from foundry_mcp.catalog import (
    get_module_spec_data,
    load_catalog,
    search_lessons_data,
)
from foundry_mcp.models import ModuleSpec, SearchLessonsResult

mcp = FastMCP("foundry-mcp")


@mcp.resource("curriculum://courses")
def list_courses() -> str:
    """Return the Learn AI-DLC series catalog."""
    return json.dumps(load_catalog()["series"], indent=2)


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
def search_lessons(query: str, course: str | None = None) -> SearchLessonsResult:
    """Search lessons across exported Learn AI-DLC courses."""
    total, items = search_lessons_data(query=query, course=course)
    return SearchLessonsResult(query=query, total=total, limit=10, offset=0, items=items)


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
def get_module_spec(course: str, module_id: str) -> ModuleSpec:
    """Fetch the full curriculum specification for one lesson module."""
    return get_module_spec_data(course=course, module_id=module_id)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
