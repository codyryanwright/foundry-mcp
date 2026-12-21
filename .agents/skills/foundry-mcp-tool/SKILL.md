---
name: foundry-mcp-tool
description: Add a new read-only MCP tool to foundry-mcp with Pydantic v2 contracts, bounded inputs, registration in server.py, and pytest coverage.
---

# Add a Read-Only Tool to `foundry-mcp`

Use this skill when adding or modifying a tool in `src/foundry_mcp/tools/`.

1. **Define the contract** in `src/foundry_mcp/models.py` (or the tool module) using Pydantic v2 `BaseModel` with explicit `Field` bounds.
2. **Create `src/foundry_mcp/tools/<tool_name>.py`** exporting `register_<tool_name>(mcp: FastMCP) -> None`.
3. **Annotate as read-only:** `@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})`.
4. **Validate inputs first** and raise `ToolError(code, message)` on invalid values.
5. **Register the tool** inside `create_server()` in `src/foundry_mcp/server.py`.
6. **Add tests** in `tests/test_tools.py` (happy path + validation error) and update `tests/test_evals.py` if the new tool covers a learner query pattern.
7. **Verify:** Run `uv run ruff check .`, `uv run mypy src`, and `uv run pytest`.
