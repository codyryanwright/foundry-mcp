---
paths:
  - "src/foundry_mcp/tools/**"
---

# Tool Safety & Contract Rules

Applies only when editing files under `src/foundry_mcp/tools/`.

- Annotate every tool with `annotations={"readOnlyHint": True, "openWorldHint": False}`.
- Validate input bounds (string lengths, pagination limits, allowlisted course IDs) before reading catalog data.
- Raise `ToolError(code, message)` with a stable uppercase code instead of raw tracebacks.
- Return Pydantic v2 models from `foundry_mcp.models` (or module-local models) rather than untyped dicts.
- Never write to `stdout` inside a tool handler.
