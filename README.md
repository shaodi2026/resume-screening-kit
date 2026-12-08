# resume-screening-kit

A zero-dependency Python toolkit for first-pass resume screening. It
parses plain-text resumes (Chinese and English), scores candidates
against a job's requirements with a fully transparent formula, grades
them A/B/C, builds a shortlist, and exports a CSV report with readable
screening reasons for every candidate.

## Compliance and responsible use

Scoring is based **only on job-related fields**: skills, years of
experience, and education level. The toolkit does not read or use
names, contact details, or any other personal attributes for scoring.

- Do **not** use this toolkit for discriminatory screening. Never add
  criteria unrelated to the job, and never use its output to filter
  candidates by age, gender, ethnicity, or any other protected or
  non-job-related characteristic.
- Screening output is a first-pass aid only. **Every result must be
  reviewed by a human** before any hiring decision. A low score can
  reflect parsing limits (see Limitations), not candidate quality.
- Handle resume files and exported reports as personal data: store
  them securely, limit access, and delete them when no longer needed.

## Use cases

- An HR team receives hundreds of plain-text resumes for one role and
  needs a ranked shortlist with reasons before manual review.
- A small business wants a consistent, explainable first pass instead
  of ad-hoc keyword searching in a spreadsheet.
- A recruiting automation pipeline needs a deterministic scoring step
  that can be unit-tested and audited, with no external API calls.

## Installation

Requires Python 3.11+. There are no third-party dependencies.

From a checkout of this repository:

```bash
pip install .
```

Or run without installing by adding `src` to `PYTHONPATH`:

```bash
PYTHONPATH=src python examples/demo.py
```

## Quick start

```python
from resume_screening_kit import (
    EducationLevel,
    JobRequirement,
    screen_resume_texts,
    shortlist,
    write_csv,
)

job = JobRequirement(
    title="Backend Engineer",
    required_skills=("Python", "SQL"),
    bonus_skills=("Docker", "Kubernetes"),
    min_years=3.0,
    min_education=EducationLevel.BACHELOR,
)

resumes = [
    ("Zhang San", "硕士毕业，6年工作经验。熟悉 Python、SQL 与 Docker。"),
    ("Li Si", "Bachelor degree, 4 years of experience. Python and SQL."),
]

scored = screen_resume_texts(resumes, job)
for candidate in shortlist(scored, top_n=2, min_grade="B"):
    print(candidate.name, candidate.score, candidate.grade)
    print(candidate.reason_summary)

write_csv(scored, "screening-report.csv")
```

## Example output

Running `PYTHONPATH=src python examples/demo.py` produces exactly:

```text
Screening results for: Backend Engineer
============================================================
Zhang San: score=91.00 grade=A
  - Matched required skills: Python, SQL
  - Matched bonus skills: Docker
  - Experience 6 years meets minimum 3 years
  - Education master meets minimum bachelor
Li Si: score=82.00 grade=A
  - Matched required skills: Python, SQL
  - Experience 4 years meets minimum 3 years
  - Education bachelor meets minimum bachelor
Wang Wu: score=16.67 grade=C
  - Missing required skills: Python, SQL
  - Experience 1 years below minimum 3 years
  - Education bachelor meets minimum bachelor

Shortlist (top 2, grade B or above):
  Zhang San (91.00, A)
  Li Si (82.00, A)

Summary: {'count': 3, 'average_score': 63.22, 'median_score': 82.0, 'max_score': 91.0, 'min_score': 16.67, 'grade_counts': {'A': 2, 'B': 0, 'C': 1}, 'missing_required_rate': 0.3333}

CSV report:
name,score,grade,years_experience,education,matched_required,missing_required,matched_bonus,email,phone,reason_summary
Zhang San,91.00,A,6,master,Python|SQL,,Docker,zhangsan@example.com,13900001111,"Matched required skills: Python, SQL; Matched bonus skills: Docker; Experience 6 years meets minimum 3 years; Education master meets minimum bachelor"
Li Si,82.00,A,4,bachelor,Python|SQL,,,lisi@example.com,,"Matched required skills: Python, SQL; Experience 4 years meets minimum 3 years; Education bachelor meets minimum bachelor"
Wang Wu,16.67,C,1,bachelor,,Python|SQL,,wangwu@example.com,,"Missing required skills: Python, SQL; Experience 1 years below minimum 3 years; Education bachelor meets minimum bachelor"
```

## How scoring works

Total score (0–100) = skill score + years score + education score −
missing-required penalty, clamped to [0, 100].

| Component | Default weight | Rule |
| --- | --- | --- |
| Skills | 60 | `weight × (0.7 × required ratio + 0.3 × bonus ratio)`; single-list and empty-list cases use that list's ratio or full weight |
| Years | 20 | `weight × min(1, years / min_years)`; full weight when no minimum |
| Education | 20 | `weight × min(1, level / min_level)` on the ordered scale none < associate < bachelor < master < phd; full weight when no minimum |
| Penalty | 5 per missing required skill | Subtracted after the three components; missing skills are also flagged in the reasons |

Grades: A ≥ 80, B ≥ 60, C < 60 (thresholds are configurable).
Weights, penalty, and thresholds are parameters of `JobRequirement`
and the screening functions, so a team can tune them and unit-test the
effect. Batch results sort by score descending with name as the
deterministic tie-break.

## Feature matrix

| Capability | API | Notes |
| --- | --- | --- |
| Skill extraction | `extract_skills`, `parse_resume` | Bilingual dictionary (Chinese/English aliases), word-boundary matching for Latin aliases, custom dictionaries supported |
| Experience extraction | `extract_years_experience` | Explicit statements ("5年经验", "5 years of experience") take priority; otherwise year-range span ("2019-2023", "2021至今") |
| Education extraction | `extract_education` | Highest level wins: 本科/硕士/博士/大专 and bachelor/master/phd/associate |
| Contact extraction | `extract_email`, `extract_phone` | Email regex; China mobile and international phone patterns |
| Scoring | `score_candidate` | Transparent weighted formula, missing-required penalty and flags |
| Reasons | `ScoredCandidate.reasons` | Matched/missing skills, years and education vs. minimums |
| Grading & shortlist | `grade_for_score`, `shortlist`, `group_by_grade` | A/B/C with configurable thresholds; Top-N with optional minimum grade |
| Batch screening | `screen_resume_texts`, `screen_profiles` | Deterministic ordering |
| Reporting | `write_csv`, `to_csv_string`, `summary_stats` | CSV with name/score/grade/reason summary; count, average, median, grade distribution, missing-required rate |

## Limitations

- Input is plain text. PDF/Word parsing, OCR, and layout analysis are
  out of scope; convert resumes to text first.
- Skill matching is dictionary-based. Skills outside the dictionary
  are missed unless you pass a custom dictionary, and synonyms not
  listed as aliases will not match.
- Years of experience is a heuristic: explicit statements win, and
  year ranges measure the overall span, which can overstate experience
  when there are career gaps.
- Education detection looks for level keywords; it does not verify
  credentials or institution quality.
- Scores compare candidates against one job definition. They are not
  a measure of overall candidate quality and must be human-reviewed.

## Commercial use: AI automation services

This toolkit is the open core of an AI automation service for small
and mid-sized companies and HR teams: a customized first-pass resume
screening pipeline built around your roles. A typical engagement
covers a role-specific skill dictionary and scoring weights, batch
ingestion of your resume files (text, PDF, or ATS export), a ranked
shortlist report with per-candidate reasons your recruiters can audit,
and integration with your existing hiring workflow. Because the
scoring formula is transparent and testable, your team can see exactly
why each candidate ranked where they did — and adjust the criteria
instead of trusting a black box.

## Roadmap

- PDF/Word text extraction helpers (optional, keeping the core
  zero-dependency).
- Configurable skill dictionaries loaded from JSON/CSV files.
- Per-skill weights and must-have knock-out rules.
- JSON report export alongside CSV.
- Localized reason text (Chinese/English).

## Testing

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

The suite includes fixed-seed randomized tests: hundreds of random
candidate profiles are scored by both the library and an independent
brute-force reference implementation of the scoring specification, and
randomly generated resumes with known ground truth are checked against
the parser.

## License

MIT. See [LICENSE](LICENSE).
