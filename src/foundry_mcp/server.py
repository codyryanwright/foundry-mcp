"""Step 03: FastMCP server with modular resources and reusable prompts."""

from __future__ import annotations

from fastmcp import FastMCP

from foundry_mcp.catalog import get_module_spec_data, search_lessons_data
from foundry_mcp.models import ModuleSpec, SearchLessonsResult
from foundry_mcp.prompts import register_prompts
from foundry_mcp.resources import register_resources

mcp = FastMCP("foundry-mcp")
register_resources(mcp)
register_prompts(mcp)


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
