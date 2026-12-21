"""Paginated, read-only lesson search tool."""

from __future__ import annotations

from fastmcp import FastMCP

from foundry_mcp.catalog import search_lessons_data
from foundry_mcp.models import SearchLessonsResult, ToolError

MAX_QUERY_LENGTH = 120
MAX_LIMIT = 25


def register_search_lessons(mcp: FastMCP) -> None:
    """Register the bounded, paginated search_lessons tool."""

    @mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
    def search_lessons(
        query: str,
        course: str | None = None,
        limit: int = 10,
        offset: int = 0,
    ) -> SearchLessonsResult:
        """Search lessons across exported Learn AI-DLC courses with safe pagination."""
        if len(query) > MAX_QUERY_LENGTH:
            raise ToolError(
                "QUERY_TOO_LONG",
                f"Query must be {MAX_QUERY_LENGTH} characters or fewer.",
            )
        if limit < 1 or limit > MAX_LIMIT:
            raise ToolError("INVALID_LIMIT", f"Limit must be between 1 and {MAX_LIMIT}.")
        if offset < 0:
            raise ToolError("INVALID_OFFSET", "Offset must be zero or greater.")

        total, items = search_lessons_data(
            query=query,
            course=course,
            limit=limit,
            offset=offset,
        )
        return SearchLessonsResult(
            query=query,
            total=total,
            limit=limit,
            offset=offset,
            items=items,
        )
