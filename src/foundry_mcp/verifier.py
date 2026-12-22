"""Deterministic local challenge verifier for foundry-mcp.

Runs real fastmcp.Client protocol checks plus repository harness checks so learners
can build onto foundry-mcp locally and confirm their implementation works.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastmcp import Client, FastMCP

from foundry_mcp.server import create_server
from foundry_mcp.tools.check_context_budget import evaluate_context_budget

REPO_ROOT = Path(__file__).resolve().parents[2]
RECEIPT_SALT = "foundry-mcp:v1:"


@dataclass(frozen=True)
class CheckResult:
    """Single named verification check result."""

    name: str
    passed: bool
    detail: str


@dataclass(frozen=True)
class ChallengeSpec:
    """Metadata for a single local build-on challenge."""

    id: str
    course: str
    title: str
    summary: str


CHALLENGE_SPECS: tuple[ChallengeSpec, ...] = (
    ChallengeSpec(
        id="ch-01",
        course="learn-mcps",
        title="Add get_glossary_by_category Tool",
        summary=(
            "Register a read-only get_glossary_by_category(category) tool with "
            "Pydantic output and structured ToolError handling."
        ),
    ),
    ChallengeSpec(
        id="ch-02",
        course="learn-mcps",
        title="Add Pagination & Input Guardrails",
        summary=(
            "Bound limit (1..25), offset (>= 0), and category length (<= 60 chars) "
            "on get_glossary_by_category."
        ),
    ),
    ChallengeSpec(
        id="ch-03",
        course="learn-mcps",
        title="Add Deterministic Eval Matrix Cases",
        summary=(
            "Add happy-path and invalid-input tests for get_glossary_by_category "
            "in tests/test_evals.py."
        ),
    ),
    ChallengeSpec(
        id="ch-04",
        course="learn-mcps",
        title="Instrument Tool with OpenTelemetry Spans",
        summary=(
            "Wrap get_glossary_by_category execution in traced_span(...) and "
            "preserve streamable-http server wiring."
        ),
    ),
    ChallengeSpec(
        id="ch-w1",
        course="learn-ai-workflows",
        title="Add Scoped tests/** Rule & Lean AGENTS.md",
        summary=(
            "Keep AGENTS.md <= 60 lines and add a scoped rule under .agents/rules/ "
            "targeting tests/** without **/* globs."
        ),
    ),
    ChallengeSpec(
        id="ch-w2",
        course="learn-ai-workflows",
        title="Author a Crisp Lazy-Loaded SKILL.md",
        summary=(
            "Add a new skill under .agents/skills/<name>/SKILL.md with frontmatter "
            "and explicit positive/negative trigger boundaries."
        ),
    ),
    ChallengeSpec(
        id="ch-w3",
        course="learn-ai-workflows",
        title="Add Deterministic Pre-PR Verification Hook",
        summary=(
            "Create scripts/verify_pr.py or scripts/pre_pr_check.sh running ruff, "
            "mypy, and pytest cleanly."
        ),
    ),
    ChallengeSpec(
        id="ch-w4",
        course="learn-ai-workflows",
        title="Pass Full Production Harness Audit",
        summary="Combine ch-w1, ch-w2, ch-01, and passing pytest into one verified harness.",
    ),
)

CHALLENGE_BY_ID: dict[str, ChallengeSpec] = {spec.id: spec for spec in CHALLENGE_SPECS}


def compute_receipt(challenge_id: str) -> str:
    """Compute the deterministic offline receipt code for a passing challenge."""
    digest = hashlib.sha256(f"{RECEIPT_SALT}{challenge_id}".encode()).hexdigest()[:8].upper()
    code = challenge_id.upper().replace("-", "")
    return f"FDRY-{code}-{digest}"


def _read_only_hint(tool: Any) -> bool | None:
    annotations = getattr(tool, "annotations", None)
    if annotations is None:
        return None
    val = getattr(annotations, "read_only_hint", None)
    if val is None:
        val = getattr(annotations, "readOnlyHint", None)
    return val if isinstance(val, bool) else None


def _input_schema_props(tool: Any) -> dict[str, Any]:
    schema = getattr(tool, "input_schema", None) or getattr(tool, "inputSchema", None) or {}
    props = schema.get("properties", {}) if isinstance(schema, dict) else {}
    return props if isinstance(props, dict) else {}


def _extract_tool_text(result: Any) -> str:
    content = getattr(result, "content", None) or []
    for block in content:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            return text
    return ""


async def _call_expect_error(
    client: Client[Any],
    tool_name: str,
    arguments: dict[str, Any],
) -> tuple[bool, str]:
    try:
        result = await client.call_tool(tool_name, arguments)
    except Exception as exc:
        return True, str(exc)

    if getattr(result, "is_error", False) or getattr(result, "isError", False):
        return True, _extract_tool_text(result)
    return False, _extract_tool_text(result)


def _extract_items_count(payload_text: str) -> int | None:
    try:
        data = json.loads(payload_text)
    except json.JSONDecodeError:
        return None
    if isinstance(data, list):
        return len(data)
    if isinstance(data, dict):
        items = data.get("items")
        if isinstance(items, list):
            return len(items)
    return None


async def _verify_ch01_async(server_factory: Callable[[], FastMCP]) -> list[CheckResult]:
    results: list[CheckResult] = []
    server = server_factory()
    async with Client(server) as client:
        tools = await client.list_tools()
        target = next((t for t in tools if t.name == "get_glossary_by_category"), None)
        if target is None:
            return [
                CheckResult(
                    "tool-registered",
                    False,
                    "Tool 'get_glossary_by_category' is not registered on create_server(). "
                    "Add it under src/foundry_mcp/tools/ and register it in server.py.",
                )
            ]
        results.append(
            CheckResult(
                "tool-registered",
                True,
                "Found 'get_glossary_by_category' registered on create_server().",
            )
        )

        hint = _read_only_hint(target)
        results.append(
            CheckResult(
                "read-only-hint",
                hint is True,
                "readOnlyHint=True annotation present."
                if hint is True
                else "Set annotations={'readOnlyHint': True, 'openWorldHint': False} on the tool.",
            )
        )

        props = _input_schema_props(target)
        results.append(
            CheckResult(
                "category-param",
                "category" in props,
                "Input schema exposes 'category' parameter."
                if "category" in props
                else "Add a 'category: str' parameter to get_glossary_by_category.",
            )
        )

        try:
            call_result = await client.call_tool(
                "get_glossary_by_category", {"category": "Core Concepts"}
            )
            text = _extract_tool_text(call_result)
            count = _extract_items_count(text)
            valid_ok = count is not None and count >= 1
            results.append(
                CheckResult(
                    "valid-lookup",
                    valid_ok,
                    f"Returned {count} glossary items for 'Core Concepts'."
                    if valid_ok
                    else "Expected JSON list or {items: [...]} with >= 1 entry for "
                    "'Core Concepts'.",
                )
            )
        except Exception as exc:
            results.append(
                CheckResult(
                    "valid-lookup",
                    False,
                    f"Calling get_glossary_by_category('Core Concepts') failed: {exc}",
                )
            )

        errored, detail = await _call_expect_error(
            client, "get_glossary_by_category", {"category": "__invalid_category__"}
        )
        results.append(
            CheckResult(
                "invalid-category-error",
                errored,
                "Unknown category rejected with structured error."
                if errored
                else f"Expected ToolError for unknown category, got payload: {detail[:120]}",
            )
        )
    return results


def verify_ch01(server_factory: Callable[[], FastMCP] = create_server) -> list[CheckResult]:
    """Verify Challenge 1: read-only get_glossary_by_category tool and error contract."""
    return asyncio.run(_verify_ch01_async(server_factory))


async def _verify_ch02_async(server_factory: Callable[[], FastMCP]) -> list[CheckResult]:
    results: list[CheckResult] = []
    server = server_factory()
    async with Client(server) as client:
        tools = await client.list_tools()
        target = next((t for t in tools if t.name == "get_glossary_by_category"), None)
        if target is None:
            return [
                CheckResult(
                    "tool-registered",
                    False,
                    "Complete ch-01 first: 'get_glossary_by_category' is not registered.",
                )
            ]

        props = _input_schema_props(target)
        has_pagination = "limit" in props and "offset" in props
        results.append(
            CheckResult(
                "pagination-schema",
                has_pagination,
                "Input schema exposes 'limit' and 'offset'."
                if has_pagination
                else "Add 'limit: int = 10' and 'offset: int = 0' parameters.",
            )
        )
        if not has_pagination:
            return results

        try:
            slice_res = await client.call_tool(
                "get_glossary_by_category",
                {"category": "Core Concepts", "limit": 1, "offset": 0},
            )
            count = _extract_items_count(_extract_tool_text(slice_res))
            results.append(
                CheckResult(
                    "pagination-slice",
                    count == 1,
                    "limit=1, offset=0 returned exactly 1 item."
                    if count == 1
                    else f"Expected exactly 1 item for limit=1, got {count}.",
                )
            )
        except Exception as exc:
            results.append(
                CheckResult("pagination-slice", False, f"Paginated lookup failed: {exc}")
            )

        bad_limit, _ = await _call_expect_error(
            client,
            "get_glossary_by_category",
            {"category": "Core Concepts", "limit": 99, "offset": 0},
        )
        results.append(
            CheckResult(
                "limit-bound",
                bad_limit,
                "limit=99 rejected." if bad_limit else "Reject limit > 25 with ToolError.",
            )
        )

        bad_offset, _ = await _call_expect_error(
            client,
            "get_glossary_by_category",
            {"category": "Core Concepts", "limit": 5, "offset": -1},
        )
        results.append(
            CheckResult(
                "offset-bound",
                bad_offset,
                "offset=-1 rejected." if bad_offset else "Reject offset < 0 with ToolError.",
            )
        )

        too_long, _ = await _call_expect_error(
            client,
            "get_glossary_by_category",
            {"category": "x" * 65, "limit": 5, "offset": 0},
        )
        results.append(
            CheckResult(
                "category-length-bound",
                too_long,
                "Overlong category (>60 chars) rejected."
                if too_long
                else "Reject category strings longer than 60 characters with ToolError.",
            )
        )
    return results


def verify_ch02(server_factory: Callable[[], FastMCP] = create_server) -> list[CheckResult]:
    """Verify Challenge 2: pagination and input guardrails on get_glossary_by_category."""
    return asyncio.run(_verify_ch02_async(server_factory))


def verify_ch03(repo_root: Path = REPO_ROOT, run_pytest: bool = True) -> list[CheckResult]:
    """Verify Challenge 3: deterministic eval cases added to tests/test_evals.py."""
    evals_path = repo_root / "tests" / "test_evals.py"
    if not evals_path.exists():
        return [CheckResult("evals-file", False, "Missing tests/test_evals.py.")]

    text = evals_path.read_text(encoding="utf-8")
    has_tool_ref = "get_glossary_by_category" in text
    has_error_case = "pytest.raises" in text and "get_glossary_by_category" in text
    results = [
        CheckResult(
            "evals-coverage",
            has_tool_ref,
            "tests/test_evals.py tests get_glossary_by_category."
            if has_tool_ref
            else "Add eval cases covering get_glossary_by_category in tests/test_evals.py.",
        ),
        CheckResult(
            "evals-negative-case",
            has_error_case,
            "tests/test_evals.py includes negative/error assertions."
            if has_error_case
            else "Include a pytest.raises(...) check for invalid category or bounds.",
        ),
    ]

    if run_pytest and has_tool_ref:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(evals_path), "-q"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=False,
        )
        results.append(
            CheckResult(
                "pytest-evals",
                proc.returncode == 0,
                "pytest tests/test_evals.py passed."
                if proc.returncode == 0
                else f"pytest failed:\n{proc.stdout}\n{proc.stderr}".strip(),
            )
        )
    return results


def verify_ch04(repo_root: Path = REPO_ROOT) -> list[CheckResult]:
    """Verify Challenge 4: OpenTelemetry traced_span instrumentation and HTTP transport flag."""
    tools_dir = repo_root / "src" / "foundry_mcp" / "tools"
    matched_source = ""
    if tools_dir.exists():
        for py_file in sorted(tools_dir.glob("*.py")):
            content = py_file.read_text(encoding="utf-8")
            if "get_glossary_by_category" in content:
                matched_source = content
                break

    has_span = bool(matched_source) and "traced_span(" in matched_source
    server_path = repo_root / "src" / "foundry_mcp" / "server.py"
    server_text = server_path.read_text(encoding="utf-8") if server_path.exists() else ""
    has_http = "streamable-http" in server_text and "def create_server" in server_text

    return [
        CheckResult(
            "tool-traced-span",
            has_span,
            "get_glossary_by_category wraps execution in traced_span(...)."
            if has_span
            else "Wrap get_glossary_by_category under src/foundry_mcp/tools/ "
            "with traced_span(...).",
        ),
        CheckResult(
            "http-transport-wiring",
            has_http,
            "server.py preserves create_server() and --transport streamable-http."
            if has_http
            else "Preserve create_server() and --transport streamable-http in server.py.",
        ),
    ]


def verify_ch_w1(repo_root: Path = REPO_ROOT) -> list[CheckResult]:
    """Verify Workflow Challenge 1: lean AGENTS.md and scoped rule for tests/**."""
    agents_path = repo_root / "AGENTS.md"
    if not agents_path.exists():
        return [CheckResult("agents-md", False, "Missing root AGENTS.md.")]

    line_count = len(agents_path.read_text(encoding="utf-8").splitlines())
    budget = evaluate_context_budget([{"path": "AGENTS.md", "lines": line_count}])
    results = [
        CheckResult(
            "agents-budget",
            budget.status == "pass",
            f"AGENTS.md is {line_count} lines (status=pass)."
            if budget.status == "pass"
            else f"AGENTS.md is {line_count} lines; trim to <= 60 lines.",
        )
    ]

    rules_dir = repo_root / ".agents" / "rules"
    rule_files = sorted(rules_dir.glob("*.md")) if rules_dir.exists() else []
    has_tests_rule = False
    has_overbroad = False
    for rule_file in rule_files:
        text = rule_file.read_text(encoding="utf-8")
        if "**/*" in text:
            has_overbroad = True
        if "paths:" in text and "tests/**" in text:
            has_tests_rule = True

    results.append(
        CheckResult(
            "scoped-tests-rule",
            has_tests_rule,
            "Found scoped .agents/rules/*.md targeting tests/**."
            if has_tests_rule
            else "Add a scoped rule under .agents/rules/ with YAML paths: ['tests/**'].",
        )
    )
    results.append(
        CheckResult(
            "no-overbroad-glob",
            not has_overbroad,
            "No over-broad **/* glob found in .agents/rules/."
            if not has_overbroad
            else "Remove over-broad **/* glob from .agents/rules/.",
        )
    )
    return results


def verify_ch_w2(repo_root: Path = REPO_ROOT) -> list[CheckResult]:
    """Verify Workflow Challenge 2: custom lazy-loaded SKILL.md with trigger boundaries."""
    skills_dir = repo_root / ".agents" / "skills"
    custom_skills: list[Path] = []
    if skills_dir.exists():
        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            if skill_md.parent.name != "foundry-mcp-tool":
                custom_skills.append(skill_md)

    if not custom_skills:
        return [
            CheckResult(
                "custom-skill-exists",
                False,
                "Add a new skill at .agents/skills/<your-skill>/SKILL.md "
                "(separate from foundry-mcp-tool).",
            )
        ]

    boundary_markers = ("do not use", "not for", "only use", "when not")
    for skill_md in custom_skills:
        text = skill_md.read_text(encoding="utf-8")
        lower = text.lower()
        has_frontmatter = text.startswith("---") and "name:" in text and "description:" in text
        desc_line = next(
            (
                line.split(":", 1)[1].strip()
                for line in text.splitlines()
                if line.startswith("description:")
            ),
            "",
        )
        has_desc_len = len(desc_line) >= 40
        has_boundary = any(marker in lower for marker in boundary_markers)
        if has_frontmatter and has_desc_len and has_boundary:
            return [
                CheckResult(
                    "custom-skill-valid",
                    True,
                    f"Skill '{skill_md.parent.name}' has valid frontmatter and trigger boundaries.",
                )
            ]

    return [
        CheckResult(
            "custom-skill-valid",
            False,
            "Custom SKILL.md must include YAML frontmatter (name, description >= 40 chars) "
            "and explicit negative boundary wording (e.g. 'Do not use for...').",
        )
    ]


def verify_ch_w3(repo_root: Path = REPO_ROOT, execute_script: bool = True) -> list[CheckResult]:
    """Verify Workflow Challenge 3: deterministic pre-PR verification hook script."""
    candidates = [
        repo_root / "scripts" / "verify_pr.py",
        repo_root / "scripts" / "pre_pr_check.sh",
    ]
    script_path = next((p for p in candidates if p.exists()), None)
    if script_path is None:
        return [
            CheckResult(
                "hook-script-exists",
                False,
                "Create scripts/verify_pr.py or scripts/pre_pr_check.sh invoking "
                "ruff, mypy, and pytest.",
            )
        ]

    content = script_path.read_text(encoding="utf-8")
    required_tools = ("ruff", "mypy", "pytest")
    missing = [tool for tool in required_tools if tool not in content]
    results = [
        CheckResult(
            "hook-checks-tools",
            len(missing) == 0,
            f"{script_path.name} invokes ruff, mypy, and pytest."
            if not missing
            else f"{script_path.name} is missing checks for: {', '.join(missing)}.",
        )
    ]
    if execute_script and not missing:
        cmd = (
            [sys.executable, str(script_path)]
            if script_path.suffix == ".py"
            else ["bash", str(script_path)]
        )
        proc = subprocess.run(cmd, cwd=str(repo_root), capture_output=True, text=True, check=False)
        results.append(
            CheckResult(
                "hook-script-passes",
                proc.returncode == 0,
                f"{script_path.name} exited with code 0."
                if proc.returncode == 0
                else f"{script_path.name} failed (exit {proc.returncode}): "
                f"{(proc.stderr or proc.stdout).strip()[:200]}",
            )
        )
    return results


def verify_ch_w4(
    repo_root: Path = REPO_ROOT,
    server_factory: Callable[[], FastMCP] = create_server,
) -> list[CheckResult]:
    """Verify Workflow Challenge 4: end-to-end minimal production harness audit."""
    results: list[CheckResult] = []
    results.extend(verify_ch_w1(repo_root=repo_root))
    results.extend(verify_ch_w2(repo_root=repo_root))
    results.extend(verify_ch01(server_factory=server_factory))
    return results


def run_challenge(challenge_id: str) -> tuple[bool, list[CheckResult], str]:
    """Execute checks for a challenge ID and return (passed, results, receipt_or_empty)."""
    runners: dict[str, Callable[[], list[CheckResult]]] = {
        "ch-01": verify_ch01,
        "ch-02": verify_ch02,
        "ch-03": verify_ch03,
        "ch-04": verify_ch04,
        "ch-w1": verify_ch_w1,
        "ch-w2": verify_ch_w2,
        "ch-w3": verify_ch_w3,
        "ch-w4": verify_ch_w4,
    }
    if challenge_id not in runners:
        valid = ", ".join(sorted(runners))
        raise ValueError(f"Unknown challenge '{challenge_id}'. Valid values: {valid}")
    results = runners[challenge_id]()
    passed = all(r.passed for r in results)
    receipt = compute_receipt(challenge_id) if passed else ""
    return passed, results, receipt


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="foundry-verify",
        description="Verify local build-on challenges for codyryanwright/foundry-mcp.",
    )
    parser.add_argument("challenge_id", nargs="?", help="Challenge ID (e.g. ch-01, ch-w1).")
    parser.add_argument("--list", action="store_true", help="List all available challenges.")
    args = parser.parse_args(argv)

    if args.list or not args.challenge_id:
        for spec in CHALLENGE_SPECS:
            print(f"{spec.id:6s} [{spec.course}] {spec.title}")
        return

    try:
        passed, results, receipt = run_challenge(args.challenge_id)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc

    spec = CHALLENGE_BY_ID[args.challenge_id]
    print(f"Challenge {spec.id}: {spec.title} ({spec.course})")
    for item in results:
        tag = "PASS" if item.passed else "FAIL"
        print(f"  [{tag}] {item.name}: {item.detail}")

    if passed:
        print(f"\nALL CHECKS PASSED. Verification receipt: {receipt}")
        raise SystemExit(0)

    print("\nSome checks failed. Fix the items above and re-run foundry-verify.")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
