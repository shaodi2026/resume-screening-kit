"""Transparent, job-related scoring of candidates against a job.

Score = skill score + years score + education score - missing-required
penalty, clamped to [0, 100] and rounded to 2 decimals.

- Skill score: ``skill_weight * (0.7 * required_ratio + 0.3 * bonus_ratio)``
  when both lists are non-empty; when only one list is non-empty it uses
  that list's ratio alone; when both are empty the full skill weight is
  awarded (no skill requirement to miss).
- Years score: ``years_weight * min(1, years / min_years)``; full weight
  when ``min_years`` is 0.
- Education score: ``education_weight * min(1, level / min_level)`` using
  the ordered EducationLevel values; full weight when no minimum is set.
- Penalty: ``missing_required_penalty`` per missing required skill.

Skill matching is case-insensitive and compares canonical names exactly
after stripping whitespace.
"""

from __future__ import annotations

from .models import EducationLevel, JobRequirement, ResumeProfile, ScoredCandidate


def _normalize(skill: str) -> str:
    return skill.strip().lower()


def grade_for_score(score: float, a_threshold: float = 80.0, b_threshold: float = 60.0) -> str:
    """Map a score to grade A/B/C. Thresholds are inclusive lower bounds."""
    if not (0 <= b_threshold <= a_threshold <= 100):
        raise ValueError("thresholds must satisfy 0 <= b <= a <= 100")
    if score >= a_threshold:
        return "A"
    if score >= b_threshold:
        return "B"
    return "C"


def _skill_breakdown(
    profile: ResumeProfile, job: JobRequirement
) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...], float]:
    have = {_normalize(s) for s in profile.skills}
    matched_required = tuple(s for s in job.required_skills if _normalize(s) in have)
    missing_required = tuple(s for s in job.required_skills if _normalize(s) not in have)
    matched_bonus = tuple(s for s in job.bonus_skills if _normalize(s) in have)

    req_ratio = (
        len(matched_required) / len(job.required_skills) if job.required_skills else None
    )
    bonus_ratio = len(matched_bonus) / len(job.bonus_skills) if job.bonus_skills else None

    if req_ratio is not None and bonus_ratio is not None:
        ratio = 0.7 * req_ratio + 0.3 * bonus_ratio
    elif req_ratio is not None:
        ratio = req_ratio
    elif bonus_ratio is not None:
        ratio = bonus_ratio
    else:
        ratio = 1.0
    return matched_required, missing_required, matched_bonus, job.skill_weight * ratio


def _years_score(profile: ResumeProfile, job: JobRequirement) -> float:
    if job.min_years <= 0:
        return job.years_weight
    return job.years_weight * min(1.0, profile.years_experience / job.min_years)


def _education_score(profile: ResumeProfile, job: JobRequirement) -> float:
    if job.min_education == EducationLevel.NONE:
        return job.education_weight
    return job.education_weight * min(
        1.0, int(profile.education) / int(job.min_education)
    )


def build_reasons(
    profile: ResumeProfile,
    job: JobRequirement,
    matched_required: tuple[str, ...],
    missing_required: tuple[str, ...],
    matched_bonus: tuple[str, ...],
) -> tuple[str, ...]:
    """Build human-readable screening reasons for one candidate."""
    reasons: list[str] = []
    if matched_required:
        reasons.append(f"Matched required skills: {', '.join(matched_required)}")
    if missing_required:
        reasons.append(f"Missing required skills: {', '.join(missing_required)}")
    if matched_bonus:
        reasons.append(f"Matched bonus skills: {', '.join(matched_bonus)}")
    if not matched_required and not missing_required and not matched_bonus:
        reasons.append("No skill requirements specified")

    years = profile.years_experience
    if job.min_years > 0:
        if years >= job.min_years:
            reasons.append(
                f"Experience {years:g} years meets minimum {job.min_years:g} years"
            )
        else:
            reasons.append(
                f"Experience {years:g} years below minimum {job.min_years:g} years"
            )
    else:
        reasons.append(f"Experience {years:g} years (no minimum required)")

    if job.min_education != EducationLevel.NONE:
        if profile.education >= job.min_education:
            reasons.append(
                f"Education {profile.education.label} meets minimum "
                f"{job.min_education.label}"
            )
        else:
            reasons.append(
                f"Education {profile.education.label} below minimum "
                f"{job.min_education.label}"
            )
    else:
        reasons.append(f"Education {profile.education.label} (no minimum required)")
    return tuple(reasons)


def score_candidate(
    profile: ResumeProfile,
    job: JobRequirement,
    a_threshold: float = 80.0,
    b_threshold: float = 60.0,
) -> ScoredCandidate:
    """Score one candidate against a job requirement."""
    matched_required, missing_required, matched_bonus, skill_score = _skill_breakdown(
        profile, job
    )
    years_score = _years_score(profile, job)
    education_score = _education_score(profile, job)
    penalty = job.missing_required_penalty * len(missing_required)
    total = max(0.0, min(100.0, skill_score + years_score + education_score - penalty))
    total = round(total, 2)
    return ScoredCandidate(
        profile=profile,
        score=total,
        grade=grade_for_score(total, a_threshold, b_threshold),
        matched_required=matched_required,
        missing_required=missing_required,
        matched_bonus=matched_bonus,
        skill_score=round(skill_score, 2),
        years_score=round(years_score, 2),
        education_score=round(education_score, 2),
        penalty=round(penalty, 2),
        reasons=build_reasons(
            profile, job, matched_required, missing_required, matched_bonus
        ),
    )
