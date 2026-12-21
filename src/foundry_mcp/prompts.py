"""Explicit, user-triggered MCP prompts for Learn AI-DLC."""

from __future__ import annotations

from fastmcp import FastMCP

from foundry_mcp.catalog import get_glossary_term_data


def register_prompts(mcp: FastMCP) -> None:
    """Register reusable prompt templates on the given FastMCP instance."""

    @mcp.prompt()
    def explain_concept(term: str, tier: str = "intuition") -> str:
        """Explain a glossary term tailored to a Learn AI-DLC escalator tier."""
        entry = get_glossary_term_data(term)
        return (
            f"Explain '{entry['term']}' for a learner at the '{tier}' tier.\n\n"
            f"Plain-English definition: {entry['oneLiner']}\n"
            f"Everyday analogy: {entry['analogy']}\n"
            f"First principles: {entry['firstPrinciples']}\n\n"
            "Keep the tone practical and non-patronizing."
        )

    @mcp.prompt()
    def review_harness_diff(diff: str) -> str:
        """Review an AI agent configuration diff for bloat, scope, and safety."""
        return (
            "Review the following agent configuration diff against Learn AI-DLC hygiene rules:\n"
            "1. Flag always-on context bloat (root AGENTS.md should stay concise).\n"
            "2. Check that domain-specific rules use scoped globs or nested directories.\n"
            "3. Ensure deterministic safety checks belong in hooks/CI, not prose.\n"
            "4. Flag any secrets or overly broad MCP permissions.\n\n"
            f"```diff\n{diff}\n```"
        )
