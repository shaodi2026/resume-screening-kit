"""Core data models for resume screening."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum


class EducationLevel(IntEnum):
    """Education levels ordered from lowest to highest."""

    NONE = 0
    ASSOCIATE = 1
    BACHELOR = 2
    MASTER = 3
    PHD = 4

    @property
    def label(self) -> str:
        return {
            EducationLevel.NONE: "none",
            EducationLevel.ASSOCIATE: "associate",
            EducationLevel.BACHELOR: "bachelor",
            EducationLevel.MASTER: "master",
            EducationLevel.PHD: "phd",
        }[self]


@dataclass(frozen=True)
class ResumeProfile:
    """Structured information extracted from a plain-text resume."""

    name: str
    skills: tuple[str, ...] = ()
    years_experience: float = 0.0
    education: EducationLevel = EducationLevel.NONE
    email: str | None = None
    phone: str | None = None
    raw_text: str = ""

    def __post_init__(self) -> None:
        if self.years_experience < 0:
            raise ValueError("years_experience must be >= 0")


@dataclass(frozen=True)
class JobRequirement:
    """Job requirements used for scoring.

    Weights must be non-negative and sum to 100 (within tolerance).
    Scoring uses only job-related fields: skills, years of experience,
    and education level.
    """

    title: str
    required_skills: tuple[str, ...] = ()
    bonus_skills: tuple[str, ...] = ()
    min_years: float = 0.0
    min_education: EducationLevel = EducationLevel.NONE
    skill_weight: float = 60.0
    years_weight: float = 20.0
    education_weight: float = 20.0
    missing_required_penalty: float = 5.0

    def __post_init__(self) -> None:
        if self.min_years < 0:
            raise ValueError("min_years must be >= 0")
        for name, w in (
            ("skill_weight", self.skill_weight),
            ("years_weight", self.years_weight),
            ("education_weight", self.education_weight),
        ):
            if w < 0:
                raise ValueError(f"{name} must be >= 0")
        total = self.skill_weight + self.years_weight + self.education_weight
        if abs(total - 100.0) > 1e-6:
            raise ValueError(f"weights must sum to 100, got {total}")
        if self.missing_required_penalty < 0:
            raise ValueError("missing_required_penalty must be >= 0")
        overlap = {s.lower() for s in self.required_skills} & {
            s.lower() for s in self.bonus_skills
        }
        if overlap:
            raise ValueError(f"skills cannot be both required and bonus: {sorted(overlap)}")


@dataclass(frozen=True)
class ScoredCandidate:
    """A candidate profile with its screening score and explanation."""

    profile: ResumeProfile
    score: float
    grade: str
    matched_required: tuple[str, ...] = ()
    missing_required: tuple[str, ...] = ()
    matched_bonus: tuple[str, ...] = ()
    skill_score: float = 0.0
    years_score: float = 0.0
    education_score: float = 0.0
    penalty: float = 0.0
    reasons: tuple[str, ...] = field(default_factory=tuple)

    @property
    def name(self) -> str:
        return self.profile.name

    @property
    def reason_summary(self) -> str:
        return "; ".join(self.reasons)
