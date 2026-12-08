"""Demo: screen three plain-text resumes for a backend engineer role.

Run from the repository root:

    PYTHONPATH=src python examples/demo.py
"""

from resume_screening_kit import (
    EducationLevel,
    JobRequirement,
    screen_resume_texts,
    shortlist,
    summary_stats,
    to_csv_string,
)

JOB = JobRequirement(
    title="Backend Engineer",
    required_skills=("Python", "SQL"),
    bonus_skills=("Docker", "Kubernetes"),
    min_years=3.0,
    min_education=EducationLevel.BACHELOR,
)

RESUMES = [
    (
        "Zhang San",
        "姓名: Zhang San\n"
        "硕士毕业，6年工作经验。熟悉 Python、SQL 与 Docker，"
        "做过机器学习项目。邮箱 zhangsan@example.com，电话 13900001111。",
    ),
    (
        "Li Si",
        "Li Si\n"
        "Bachelor degree, 4 years of experience. Python and SQL developer, "
        "uses Git and Linux daily. Email lisi@example.com.",
    ),
    (
        "Wang Wu",
        "Wang Wu\n"
        "本科在读，1年经验。熟悉 Excel 与数据分析，"
        "希望转行做开发。邮箱 wangwu@example.com。",
    ),
]


def main() -> None:
    scored = screen_resume_texts(RESUMES, JOB)

    print(f"Screening results for: {JOB.title}")
    print("=" * 60)
    for candidate in scored:
        print(f"{candidate.name}: score={candidate.score:.2f} grade={candidate.grade}")
        for reason in candidate.reasons:
            print(f"  - {reason}")

    print()
    print("Shortlist (top 2, grade B or above):")
    for candidate in shortlist(scored, top_n=2, min_grade="B"):
        print(f"  {candidate.name} ({candidate.score:.2f}, {candidate.grade})")

    print()
    print("Summary:", summary_stats(scored))
    print()
    print("CSV report:")
    print(to_csv_string(scored), end="")


if __name__ == "__main__":
    main()
