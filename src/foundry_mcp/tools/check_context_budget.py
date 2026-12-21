"""Deterministic always-on context-budget estimator for agent instruction files."""

from __future__ import annotations

from fastmcp import FastMCP
from pydantic import BaseModel, Field

from foundry_mcp.models import ToolError

MAX_FILES = 25
MAX_LINES_PER_FILE = 5000
ROOT_LINE_BUDGET = 60


class FileBudgetItem(BaseModel):
    """Per-file instruction line and token estimate."""

    path: str
    lines: int = Field(ge=0)
    estimated_tokens: int = Field(ge=0)
    warning: str | None = None


class ContextBudgetReport(BaseModel):
    """Summary report returned by check_context_budget."""

    total_files: int = Field(ge=0)
    total_lines: int = Field(ge=0)
    estimated_tokens: int = Field(ge=0)
    status: str
    items: list[FileBudgetItem]


def evaluate_context_budget(files: list[dict[str, int | str]]) -> ContextBudgetReport:
    """Compute a deterministic turn-1 budget report from {path, lines} entries."""
    if len(files) > MAX_FILES:
        raise ToolError("TOO_MANY_FILES", f"Provide at most {MAX_FILES} files per audit.")

    items: list[FileBudgetItem] = []
    total_lines = 0
    total_tokens = 0

    for entry in files:
        file_path = str(entry.get("path", "")).strip()
        raw_lines = entry.get("lines", 0)
        lines = int(raw_lines)
        if not file_path:
            raise ToolError("INVALID_PATH", "Each file entry must include a non-empty 'path'.")
        if lines < 0 or lines > MAX_LINES_PER_FILE:
            raise ToolError(
                "INVALID_LINE_COUNT",
                f"Line count for '{file_path}' must be between 0 and {MAX_LINES_PER_FILE}.",
            )

        est_tokens = lines * 12
        warning: str | None = None
        if file_path in {"AGENTS.md", "CLAUDE.md", "GEMINI.md"} and lines > ROOT_LINE_BUDGET:
            warning = (
                f"Root file exceeds {ROOT_LINE_BUDGET}-line target; "
                "move domain notes to scoped rules or skills."
            )

        total_lines += lines
        total_tokens += est_tokens
        items.append(
            FileBudgetItem(
                path=file_path,
                lines=lines,
                estimated_tokens=est_tokens,
                warning=warning,
            )
        )

    status = "warn" if any(item.warning for item in items) or total_tokens > 2500 else "pass"
    return ContextBudgetReport(
        total_files=len(items),
        total_lines=total_lines,
        estimated_tokens=total_tokens,
        status=status,
        items=items,
    )


def register_check_context_budget(mcp: FastMCP) -> None:
    """Register the read-only check_context_budget tool."""

    @mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
    def check_context_budget(files: list[dict[str, int | str]]) -> ContextBudgetReport:
        """Estimate turn-1 context cost for a list of {path, lines} instruction files."""
        return evaluate_context_budget(files)
