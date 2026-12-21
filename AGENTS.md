# foundry-mcp — Agent Instructions

Keep this file lean (<50 lines). Push tool-specific guidance into `.agents/rules/` and repeatable workflows into `.agents/skills/`.

## Repo Map
- `src/foundry_mcp/server.py` — `create_server()` entrypoint (`stdio` default, `streamable-http` optional).
- `src/foundry_mcp/catalog.py` — Read-only loader for `data/foundry-catalog.json`.
- `src/foundry_mcp/models.py` — Pydantic v2 contracts and `ToolError`.
- `src/foundry_mcp/tools/` — One file per MCP tool.
- `tests/` — Deterministic `pytest` unit tests and tool-selection evals.

## Non-Negotiable Invariants
- All tools and resources stay **read-only** (`readOnlyHint: True`, `openWorldHint: False`).
- Never print debug logs to `stdout` (corrupts `stdio` JSON-RPC framing).
- Regenerate `data/foundry-catalog.json` from `learn-foundry` (`npm run export:catalog`); do not hand-edit it.

## Verify Before Finishing
```bash
uv run ruff check .
uv run mypy src
uv run pytest
```
