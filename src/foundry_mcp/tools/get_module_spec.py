"""Read-only module specification lookup tool."""

from __future__ import annotations

from fastmcp import FastMCP

from foundry_mcp.catalog import get_module_spec_data
from foundry_mcp.models import ModuleSpec


def register_get_module_spec(mcp: FastMCP) -> None:
    """Register the allowlisted get_module_spec tool."""

    @mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
    def get_module_spec(course: str, module_id: str) -> ModuleSpec:
        """Fetch the full curriculum specification for one lesson module."""
        return get_module_spec_data(course=course, module_id=module_id)
