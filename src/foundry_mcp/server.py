"""Step 05: FastMCP server with stdio/Streamable HTTP transports and optional OTel tracing."""

from __future__ import annotations

import argparse

from fastmcp import FastMCP

from foundry_mcp.prompts import register_prompts
from foundry_mcp.resources import register_resources
from foundry_mcp.telemetry import traced_span
from foundry_mcp.tools.check_context_budget import register_check_context_budget
from foundry_mcp.tools.get_module_spec import register_get_module_spec
from foundry_mcp.tools.search_lessons import register_search_lessons


def create_server() -> FastMCP:
    """Build and configure the foundry-mcp FastMCP server instance."""
    with traced_span("foundry_mcp.create_server"):
        server = FastMCP("foundry-mcp")
        register_resources(server)
        register_prompts(server)
        register_search_lessons(server)
        register_get_module_spec(server)
        register_check_context_budget(server)
        return server


mcp = create_server()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the foundry-mcp companion server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="Transport protocol to serve (default: stdio).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host for streamable-http.")
    parser.add_argument("--port", type=int, default=8000, help="Port for streamable-http.")
    args = parser.parse_args()

    if args.transport == "streamable-http":
        mcp.run(transport="http", host=args.host, port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
