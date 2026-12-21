"""Pydantic v2 contracts for foundry-mcp tools and resources."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LessonSummary(BaseModel):
    """Compact summary returned when searching lessons."""

    course: str = Field(description="Course identifier, e.g. learn-mcps or learn-ai-workflows.")
    id: str = Field(description="Module slug within the course.")
    index_label: str = Field(description="Display index such as 01 or C1.")
    title: str = Field(description="Full lesson title.")
    route: str = Field(description="App route path inside the course site.")
    headline: str = Field(description="Plain-English one-line lesson summary.")


class ModuleSpec(BaseModel):
    """Full read-only specification for a single lesson module."""

    course: str
    id: str
    index_label: str
    title: str
    short_title: str
    route: str
    group: str
    estimated_minutes: int = Field(ge=1)
    headline: str
    big_picture_question: str
    primer_bullets: list[str]
    how_it_fits: str
    key_term_ids: list[str]
    tier1_brief: str
    next_module_id: str | None = None


class SearchLessonsResult(BaseModel):
    """Structured search response with pagination metadata."""

    query: str
    total: int = Field(ge=0)
    limit: int = Field(ge=1, le=25)
    offset: int = Field(ge=0)
    items: list[LessonSummary]


class ToolError(ValueError):
    """Structured, learner-safe domain error raised by read-only tools."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")
