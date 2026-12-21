"""Read-only MCP resources for the Learn AI-DLC series."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from foundry_mcp.catalog import get_glossary_term_data, load_catalog


def register_resources(mcp: FastMCP) -> None:
    """Register curriculum and glossary resources on the given FastMCP instance."""

    @mcp.resource("curriculum://courses")
    def list_courses() -> str:
        """Return the Learn AI-DLC series catalog."""
        return json.dumps(load_catalog()["series"], indent=2)

    @mcp.resource("glossary://terms/{slug}")
    def read_glossary_term(slug: str) -> str:
        """Return a single glossary term by slug (allowlisted lookup)."""
        return json.dumps(get_glossary_term_data(slug), indent=2)
