"""Step 04: Modular read-only FastMCP server with bounds, pagination, and budget tool."""

from __future__ import annotations

from fastmcp import FastMCP

from foundry_mcp.prompts import register_prompts
from foundry_mcp.resources import register_resources
from foundry_mcp.tools.check_context_budget import register_check_context_budget
from foundry_mcp.tools.get_module_spec import register_get_module_spec
from foundry_mcp.tools.search_lessons import register_search_lessons


def create_server() -> FastMCP:
    """Build and configure the foundry-mcp FastMCP server instance."""
    server = FastMCP("foundry-mcp")
    register_resources(server)
    register_prompts(server)
    register_search_lessons(server)
    register_get_module_spec(server)
    register_check_context_budget(server)
    return server


mcp = create_server()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
