"""Batch screening, grading, and shortlist generation."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from .models import JobRequirement, ResumeProfile, ScoredCandidate
from .parser import parse_resume
from .scoring import score_candidate


def screen_profiles(
    profiles: Iterable[ResumeProfile],
    job: JobRequirement,
    a_threshold: float = 80.0,
    b_threshold: float = 60.0,
) -> list[ScoredCandidate]:
    """Score profiles and return them sorted by score descending.

    Ties break by candidate name ascending so results are deterministic.
    """
    scored = [score_candidate(p, job, a_threshold, b_threshold) for p in profiles]
    scored.sort(key=lambda c: (-c.score, c.name))
    return scored


def screen_resume_texts(
    resumes: Iterable[tuple[str, str] | str],
    job: JobRequirement,
    current_year: int = 2026,
    a_threshold: float = 80.0,
    b_threshold: float = 60.0,
) -> list[ScoredCandidate]:
    """Parse and screen raw resume texts.

    Each item is either a resume text string (name extracted from the
    text) or a ``(name, text)`` tuple.
    """
    profiles: list[ResumeProfile] = []
    for item in resumes:
        if isinstance(item, tuple):
            name, text = item
            profiles.append(parse_resume(text, name=name, current_year=current_year))
        else:
            profiles.append(parse_resume(item, current_year=current_year))
    return screen_profiles(profiles, job, a_threshold, b_threshold)


def shortlist(
    scored: Sequence[ScoredCandidate],
    top_n: int = 10,
    min_grade: str | None = None,
) -> list[ScoredCandidate]:
    """Return the top ``top_n`` candidates, optionally filtered by grade.

    ``min_grade`` accepts "A", "B", or "C" and keeps candidates at or
    above that grade. Input order is preserved (pass the sorted output
    of :func:`screen_profiles` for a ranked shortlist).
    """
    if top_n < 0:
        raise ValueError("top_n must be >= 0")
    grade_rank = {"A": 0, "B": 1, "C": 2}
    if min_grade is not None:
        if min_grade not in grade_rank:
            raise ValueError('min_grade must be "A", "B", "C", or None')
        cutoff = grade_rank[min_grade]
        scored = [c for c in scored if grade_rank[c.grade] <= cutoff]
    return list(scored[:top_n])


def group_by_grade(
    scored: Iterable[ScoredCandidate],
) -> dict[str, list[ScoredCandidate]]:
    """Group scored candidates by grade, always including A/B/C keys."""
    groups: dict[str, list[ScoredCandidate]] = {"A": [], "B": [], "C": []}
    for candidate in scored:
        groups[candidate.grade].append(candidate)
    return groups
