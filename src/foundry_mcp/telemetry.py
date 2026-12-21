"""Optional OpenTelemetry tracing wrapper for foundry-mcp.

Uses the OpenTelemetry API when installed (e.g. `uv sync --extra otel`)
and falls back to a zero-overhead no-op context manager for local stdio runs.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

try:
    from opentelemetry import trace as otel_trace

    _TRACER: Any = otel_trace.get_tracer("foundry-mcp")
except ImportError:  # pragma: no cover - exercised when optional extra is absent
    _TRACER = None


@contextmanager
def traced_span(name: str, attributes: dict[str, str | int] | None = None) -> Iterator[None]:
    """Emit an OpenTelemetry span if configured, otherwise act as a no-op."""
    if _TRACER is None:
        yield
        return

    with _TRACER.start_as_current_span(name) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        yield
