"""CSV reporting and summary statistics for screening batches."""

from __future__ import annotations

import csv
import io
import statistics
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import TextIO

from .models import ScoredCandidate

CSV_COLUMNS = (
    "name",
    "score",
    "grade",
    "years_experience",
    "education",
    "matched_required",
    "missing_required",
    "matched_bonus",
    "email",
    "phone",
    "reason_summary",
)


def _row(candidate: ScoredCandidate) -> dict[str, str]:
    profile = candidate.profile
    return {
        "name": profile.name,
        "score": f"{candidate.score:.2f}",
        "grade": candidate.grade,
        "years_experience": f"{profile.years_experience:g}",
        "education": profile.education.label,
        "matched_required": "|".join(candidate.matched_required),
        "missing_required": "|".join(candidate.missing_required),
        "matched_bonus": "|".join(candidate.matched_bonus),
        "email": profile.email or "",
        "phone": profile.phone or "",
        "reason_summary": candidate.reason_summary,
    }


def to_csv_string(scored: Iterable[ScoredCandidate]) -> str:
    """Render screening results as a CSV string."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(CSV_COLUMNS))
    writer.writeheader()
    for candidate in scored:
        writer.writerow(_row(candidate))
    return buffer.getvalue()


def write_csv(scored: Iterable[ScoredCandidate], target: str | Path | TextIO) -> None:
    """Write screening results as CSV to a path or text stream."""
    content = to_csv_string(scored)
    if isinstance(target, (str, Path)):
        Path(target).write_text(content, encoding="utf-8", newline="")
    else:
        target.write(content)


def summary_stats(scored: Sequence[ScoredCandidate]) -> dict[str, object]:
    """Return aggregate statistics for a screened batch.

    Keys: count, average_score, median_score, max_score, min_score,
    grade_counts (dict with A/B/C), missing_required_rate (share of
    candidates missing at least one required skill).
    """
    if not scored:
        return {
            "count": 0,
            "average_score": 0.0,
            "median_score": 0.0,
            "max_score": 0.0,
            "min_score": 0.0,
            "grade_counts": {"A": 0, "B": 0, "C": 0},
            "missing_required_rate": 0.0,
        }
    scores = [c.score for c in scored]
    grade_counts = {"A": 0, "B": 0, "C": 0}
    for candidate in scored:
        grade_counts[candidate.grade] += 1
    missing = sum(1 for c in scored if c.missing_required)
    return {
        "count": len(scored),
        "average_score": round(statistics.fmean(scores), 2),
        "median_score": round(statistics.median(scores), 2),
        "max_score": max(scores),
        "min_score": min(scores),
        "grade_counts": grade_counts,
        "missing_required_rate": round(missing / len(scored), 4),
    }
