"""Unit tests for foundry-verify covering list, failing baselines, and solved fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastmcp import FastMCP

from foundry_mcp.models import ToolError
from foundry_mcp.verifier import (
    CHALLENGE_SPECS,
    compute_receipt,
    main,
    verify_ch01,
    verify_ch02,
    verify_ch03,
    verify_ch04,
    verify_ch_w1,
    verify_ch_w2,
    verify_ch_w3,
    verify_ch_w4,
)


def _make_unsolved_server() -> FastMCP:
    return FastMCP("foundry-mcp-unsolved-test")


def _make_solved_server() -> FastMCP:
    server = FastMCP("foundry-mcp-solved-test")

    @server.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
    def get_glossary_by_category(
        category: str,
        limit: int = 10,
        offset: int = 0,
    ) -> list[dict[str, str]]:
        if len(category) > 60:
            raise ToolError("CATEGORY_TOO_LONG", "Category must be <= 60 chars.")
        if limit < 1 or limit > 25:
            raise ToolError("INVALID_LIMIT", "Limit must be between 1 and 25.")
        if offset < 0:
            raise ToolError("INVALID_OFFSET", "Offset must be >= 0.")
        if category != "Core Concepts":
            raise ToolError("UNKNOWN_CATEGORY", f"Unknown category '{category}'.")
        items = [
            {"id": "term-1", "term": "Host"},
            {"id": "term-2", "term": "Client"},
        ]
        return items[offset : offset + limit]

    return server


def test_list_prints_all_challenges(capsys: pytest.CaptureFixture[str]) -> None:
    main(["--list"])
    out = capsys.readouterr().out
    for spec in CHALLENGE_SPECS:
        assert spec.id in out


def test_receipt_format_is_deterministic() -> None:
    assert compute_receipt("ch-01") == "FDRY-CH01-81BDC225"
    assert compute_receipt("ch-w1") == "FDRY-CHW1-9DEA765E"


def test_unsolved_fixtures_cleanly_fail(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# foundry-mcp\n", encoding="utf-8")
    assert not all(r.passed for r in verify_ch01(server_factory=_make_unsolved_server))
    assert not all(r.passed for r in verify_ch02(server_factory=_make_unsolved_server))
    assert not all(r.passed for r in verify_ch03(repo_root=tmp_path, run_pytest=False))
    assert not all(r.passed for r in verify_ch04(repo_root=tmp_path))
    assert not all(r.passed for r in verify_ch_w1(repo_root=tmp_path))
    assert not all(r.passed for r in verify_ch_w2(repo_root=tmp_path))
    assert not all(r.passed for r in verify_ch_w3(repo_root=tmp_path, execute_script=False))
    assert not all(
        r.passed
        for r in verify_ch_w4(repo_root=tmp_path, server_factory=_make_unsolved_server)
    )


def test_solved_mcp_challenges_pass_ch01_and_ch02() -> None:
    assert all(r.passed for r in verify_ch01(server_factory=_make_solved_server))
    assert all(r.passed for r in verify_ch02(server_factory=_make_solved_server))


def test_solved_file_and_harness_challenges_pass_in_tmp_repo(tmp_path: Path) -> None:
    (tmp_path / "AGENTS.md").write_text("# foundry-mcp\nKeep lean.\n", encoding="utf-8")
    rules_dir = tmp_path / ".agents" / "rules"
    rules_dir.mkdir(parents=True)
    (rules_dir / "tests-safety.md").write_text(
        '---\npaths:\n  - "tests/**"\n---\nUse deterministic fixtures.\n',
        encoding="utf-8",
    )
    skill_dir = tmp_path / ".agents" / "skills" / "catalog-audit"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\n"
        "name: catalog-audit\n"
        "description: Audit catalog JSON snapshots for schema drift and missing glossary terms.\n"
        "---\n"
        "Do not use for editing Python tool handlers.\n",
        encoding="utf-8",
    )
    tools_dir = tmp_path / "src" / "foundry_mcp" / "tools"
    tools_dir.mkdir(parents=True)
    (tools_dir / "get_glossary_by_category.py").write_text(
        "def get_glossary_by_category(category: str) -> list:\n"
        "    with traced_span('tool.get_glossary_by_category'):\n"
        "        return []\n",
        encoding="utf-8",
    )
    (tmp_path / "src" / "foundry_mcp" / "server.py").write_text(
        "def create_server(): pass\n# --transport streamable-http\n",
        encoding="utf-8",
    )
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir(parents=True)
    (tests_dir / "test_evals.py").write_text(
        "def test_glossary():\n    get_glossary_by_category('Core Concepts')\n"
        "    with pytest.raises(Exception): get_glossary_by_category('bad')\n",
        encoding="utf-8",
    )
    scripts_dir = tmp_path / "scripts"
    scripts_dir.mkdir(parents=True)
    (scripts_dir / "verify_pr.py").write_text(
        "# invokes ruff mypy pytest\n",
        encoding="utf-8",
    )

    assert all(r.passed for r in verify_ch03(repo_root=tmp_path, run_pytest=False))
    assert all(r.passed for r in verify_ch04(repo_root=tmp_path))
    assert all(r.passed for r in verify_ch_w1(repo_root=tmp_path))
    assert all(r.passed for r in verify_ch_w2(repo_root=tmp_path))
    assert all(r.passed for r in verify_ch_w3(repo_root=tmp_path, execute_script=False))
    assert all(
        r.passed
        for r in verify_ch_w4(repo_root=tmp_path, server_factory=_make_solved_server)
    )
