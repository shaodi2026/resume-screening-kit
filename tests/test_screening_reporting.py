import csv
import io
import unittest

from resume_screening_kit import (
    EducationLevel,
    JobRequirement,
    ResumeProfile,
    group_by_grade,
    screen_profiles,
    screen_resume_texts,
    shortlist,
    summary_stats,
    to_csv_string,
    write_csv,
)

JOB = JobRequirement(
    title="Data Analyst",
    required_skills=("Python", "SQL"),
    bonus_skills=("Excel",),
    min_years=2.0,
    min_education=EducationLevel.BACHELOR,
)


def profile(name, skills, years, edu):
    return ResumeProfile(name=name, skills=skills, years_experience=years, education=edu)


PROFILES = [
    profile("Strong", ("Python", "SQL", "Excel"), 4.0, EducationLevel.MASTER),
    profile("Mid", ("Python", "SQL"), 2.0, EducationLevel.BACHELOR),
    profile("Weak", ("Excel",), 0.5, EducationLevel.NONE),
]


class TestScreening(unittest.TestCase):
    def test_sorted_by_score_descending(self):
        scored = screen_profiles(PROFILES, JOB)
        scores = [c.score for c in scored]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(scored[0].name, "Strong")

    def test_tie_break_by_name(self):
        tied = [
            profile("Zoe", ("Python", "SQL"), 2.0, EducationLevel.BACHELOR),
            profile("Amy", ("Python", "SQL"), 2.0, EducationLevel.BACHELOR),
        ]
        scored = screen_profiles(tied, JOB)
        self.assertEqual([c.name for c in scored], ["Amy", "Zoe"])

    def test_screen_resume_texts_tuples(self):
        scored = screen_resume_texts(
            [("Li Wei", "硕士，4年经验，熟悉 Python 与 SQL。")], JOB
        )
        self.assertEqual(len(scored), 1)
        self.assertEqual(scored[0].name, "Li Wei")
        self.assertEqual(scored[0].grade, "A")

    def test_screen_resume_texts_plain_strings(self):
        scored = screen_resume_texts(["Jane Doe\nBachelor, 3 years of experience, Python, SQL"], JOB)
        self.assertEqual(scored[0].name, "Jane Doe")

    def test_shortlist_top_n(self):
        scored = screen_profiles(PROFILES, JOB)
        top = shortlist(scored, top_n=2)
        self.assertEqual(len(top), 2)
        self.assertEqual(top[0].name, "Strong")

    def test_shortlist_min_grade(self):
        scored = screen_profiles(PROFILES, JOB)
        top = shortlist(scored, top_n=10, min_grade="B")
        self.assertTrue(all(c.grade in ("A", "B") for c in top))
        self.assertNotIn("Weak", [c.name for c in top])

    def test_shortlist_invalid(self):
        with self.assertRaises(ValueError):
            shortlist([], top_n=-1)
        with self.assertRaises(ValueError):
            shortlist([], min_grade="D")

    def test_group_by_grade(self):
        scored = screen_profiles(PROFILES, JOB)
        groups = group_by_grade(scored)
        self.assertEqual(set(groups), {"A", "B", "C"})
        self.assertEqual(sum(len(v) for v in groups.values()), 3)


class TestReporting(unittest.TestCase):
    def setUp(self):
        self.scored = screen_profiles(PROFILES, JOB)

    def test_csv_header_and_rows(self):
        content = to_csv_string(self.scored)
        rows = list(csv.DictReader(io.StringIO(content)))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["name"], "Strong")
        self.assertEqual(rows[0]["grade"], "A")
        self.assertIn("Matched required skills", rows[0]["reason_summary"])

    def test_csv_missing_required_column(self):
        rows = list(csv.DictReader(io.StringIO(to_csv_string(self.scored))))
        weak = [r for r in rows if r["name"] == "Weak"][0]
        self.assertEqual(weak["missing_required"], "Python|SQL")

    def test_write_csv_to_stream(self):
        buffer = io.StringIO()
        write_csv(self.scored, buffer)
        self.assertIn("name,score,grade", buffer.getvalue())

    def test_write_csv_to_path(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.csv"
            write_csv(self.scored, path)
            self.assertTrue(path.read_text(encoding="utf-8").startswith("name,score"))

    def test_summary_stats(self):
        stats = summary_stats(self.scored)
        self.assertEqual(stats["count"], 3)
        self.assertEqual(stats["max_score"], self.scored[0].score)
        self.assertEqual(sum(stats["grade_counts"].values()), 3)
        self.assertAlmostEqual(stats["missing_required_rate"], 1 / 3, places=4)

    def test_summary_stats_empty(self):
        stats = summary_stats([])
        self.assertEqual(stats["count"], 0)
        self.assertEqual(stats["grade_counts"], {"A": 0, "B": 0, "C": 0})


if __name__ == "__main__":
    unittest.main()
