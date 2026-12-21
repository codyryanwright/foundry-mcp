# foundry-mcp

A small, glass-box Python **Model Context Protocol (MCP)** server built with [FastMCP](https://github.com/PrefectHQ/fastmcp) and Pydantic v2. It serves real curriculum, glossary, and context-budget data exported from [`learn-foundry`](https://github.com/codyryanwright/learn-foundry) and powers the **Learn AI-DLC** course series:

- **`learn-mcps`** — build and harden this server from `step-01` to `step-06`.
- **`learn-ai-workflows`** — configure AI coding agents (`AGENTS.md`, scoped rules, skills, hooks, subagents, MCP boundaries, PR review, and harness design) on this exact repo.
- **`learn-a2a`** — extends this domain with an Agent Card and A2A delegation.

## Milestones

Check out any tag to inspect or run that stage:

| Tag | What It Adds |
|---|---|
| `step-01` | Minimal `stdio` server: `search_lessons` tool + `curriculum://courses` resource |
| `step-02` | Pydantic v2 contracts (`models.py`), `readOnlyHint`, structured errors, `pytest` |
| `step-03` | `prompts.py`, `glossary://terms/{slug}`, CI smoke check |
| `step-04` | Pagination, URI/course allowlisting, input bounds, `check_context_budget` tool |
| `step-05` | Streamable HTTP transport option + OpenTelemetry tracing spans |
| `step-06` | Deterministic tool-selection evals + full agent customization harness |

## Quick Start

```bash
uv sync
uv run foundry-mcp
```

## Verify

```bash
uv run ruff check .
uv run mypy src
uv run pytest
npx @modelcontextprotocol/inspector --cli uv run foundry-mcp --method tools/list
```
