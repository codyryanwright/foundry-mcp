# `foundry-mcp` Build-On Challenges

Extend this real Python FastMCP server on your own branch and verify every increment locally using **`fastmcp.Client`** — no API keys, cloud accounts, or external services required.

## Quick Start

```bash
git checkout -b my-challenges main
uv sync
uv run foundry-verify --list
```

Run any challenge verifier after making your edits:

```bash
uv run foundry-verify ch-01
```

When all checks pass, `foundry-verify` prints a deterministic offline receipt (e.g., `FDRY-CH01-XXXXXXXX`) that you can optionally paste into the corresponding course lesson to record **Built & Verified Locally**.

## Challenge Track Map

### `learn-mcps` Challenges
| ID | Anchor Lab | What You Build |
|---|---|---|
| `ch-01` | Lab 02 (`python-sdk`) | Add read-only `get_glossary_by_category(category)` tool with Pydantic v2 return contract, `readOnlyHint: True`, and structured `ToolError` on unknown categories. |
| `ch-02` | Lab 04 (`cloud-guardrails`) | Add bounded pagination (`limit` 1..25, `offset` >= 0) and length/allowlist guardrails (max 60 chars) to `get_glossary_by_category`. |
| `ch-03` | Lab 05 (`evals`) | Add deterministic happy-path + invalid-input eval cases for `get_glossary_by_category` in `tests/test_evals.py`. |
| `ch-04` | Lab 06 (`cloud-prod`) | Instrument `get_glossary_by_category` with `traced_span(...)` and keep `streamable-http` CLI wiring intact. |

### `learn-ai-workflows` Challenges
| ID | Anchor Module | What You Build |
|---|---|---|
| `ch-w1` | Module 03 (`scoped-rules`) | Keep `AGENTS.md` lean (<= 60 lines) and add a scoped rule in `.agents/rules/` targeting `tests/**` with no `**/*` glob. |
| `ch-w2` | Module 04 (`skills-triggers`) | Author a new lazy-loaded skill in `.agents/skills/<name>/SKILL.md` with crisp positive description and explicit negative boundary wording. |
| `ch-w3` | Module 06 (`deterministic-hooks`) | Add a deterministic pre-PR check script (`scripts/verify_pr.py` or `scripts/pre_pr_check.sh`) executing `ruff`, `mypy`, and `pytest`. |
| `ch-w4` | Module 10 (`production-harness`) | Pass the full end-to-end harness audit combining `ch-w1`, `ch-w2`, `ch-01`, and `pytest`. |

## Tip: Dogfood `foundry-mcp` While Building
Connect this repo to Claude Code, Copilot, or Gemini CLI over `stdio`, then ask your assistant to call `get_module_spec` and follow `.agents/skills/foundry-mcp-tool/SKILL.md` as you implement each challenge.
