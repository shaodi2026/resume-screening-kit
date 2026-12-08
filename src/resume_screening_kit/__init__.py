"""resume-screening-kit: transparent, job-related resume screening.

Scores are based only on job-related fields (skills, years of
experience, education level). Screening output is a first-pass aid and
must be reviewed by a human before any hiring decision.
"""

from .models import EducationLevel, JobRequirement, ResumeProfile, ScoredCandidate
from .parser import (
    SKILL_DICTIONARY,
    extract_education,
    extract_email,
    extract_name,
    extract_phone,
    extract_skills,
    extract_years_experience,
    parse_resume,
)
from .reporting import summary_stats, to_csv_string, write_csv
from .scoring import grade_for_score, score_candidate
from .screening import group_by_grade, screen_profiles, screen_resume_texts, shortlist

__version__ = "0.1.0"

__all__ = [
    "EducationLevel",
    "JobRequirement",
    "ResumeProfile",
    "SKILL_DICTIONARY",
    "ScoredCandidate",
    "__version__",
    "extract_education",
    "extract_email",
    "extract_name",
    "extract_phone",
    "extract_skills",
    "extract_years_experience",
    "grade_for_score",
    "group_by_grade",
    "parse_resume",
    "score_candidate",
    "screen_profiles",
    "screen_resume_texts",
    "shortlist",
    "summary_stats",
    "to_csv_string",
    "write_csv",
]
