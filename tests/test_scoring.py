import unittest

from resume_screening_kit import (
    EducationLevel,
    JobRequirement,
    ResumeProfile,
    grade_for_score,
    score_candidate,
)


def make_job(**overrides):
    base = dict(
        title="Backend Engineer",
        required_skills=("Python", "SQL"),
        bonus_skills=("Docker", "Kubernetes"),
        min_years=3.0,
        min_education=EducationLevel.BACHELOR,
    )
    base.update(overrides)
    return JobRequirement(**base)


def make_profile(**overrides):
    base = dict(
        name="Candidate",
        skills=("Python", "SQL", "Docker"),
        years_experience=5.0,
        education=EducationLevel.BACHELOR,
    )
    base.update(overrides)
    return ResumeProfile(**base)


class TestScoreCandidate(unittest.TestCase):
    def test_perfect_candidate(self):
        profile = make_profile(skills=("Python", "SQL", "Docker", "Kubernetes"))
        result = score_candidate(profile, make_job())
        self.assertEqual(result.score, 100.0)
        self.assertEqual(result.grade, "A")
        self.assertEqual(result.missing_required, ())
        self.assertEqual(result.penalty, 0.0)

    def test_partial_bonus(self):
        # skill: 60 * (0.7*1.0 + 0.3*0.5) = 51; years 20; edu 20 -> 91
        result = score_candidate(make_profile(), make_job())
        self.assertEqual(result.skill_score, 51.0)
        self.assertEqual(result.score, 91.0)
        self.assertEqual(result.matched_bonus, ("Docker",))

    def test_missing_required_penalty_and_flag(self):
        profile = make_profile(skills=("Python",))
        result = score_candidate(profile, make_job())
        self.assertEqual(result.missing_required, ("SQL",))
        self.assertEqual(result.penalty, 5.0)
        # skill: 60*(0.7*0.5+0.3*0)=21; years 20; edu 20; -5 -> 56
        self.assertEqual(result.score, 56.0)
        self.assertEqual(result.grade, "C")

    def test_years_below_minimum_partial_credit(self):
        profile = make_profile(years_experience=1.5)
        result = score_candidate(profile, make_job())
        self.assertEqual(result.years_score, 10.0)

    def test_years_above_minimum_capped(self):
        profile = make_profile(years_experience=30.0)
        result = score_candidate(profile, make_job())
        self.assertEqual(result.years_score, 20.0)

    def test_education_below_minimum_partial_credit(self):
        profile = make_profile(education=EducationLevel.ASSOCIATE)
        result = score_candidate(profile, make_job())
        self.assertEqual(result.education_score, 10.0)

    def test_education_above_minimum_capped(self):
        profile = make_profile(education=EducationLevel.PHD)
        result = score_candidate(profile, make_job())
        self.assertEqual(result.education_score, 20.0)

    def test_no_requirements_full_score(self):
        job = JobRequirement(title="Any")
        profile = make_profile(skills=(), years_experience=0.0,
                               education=EducationLevel.NONE)
        self.assertEqual(score_candidate(profile, job).score, 100.0)

    def test_score_clamped_at_zero(self):
        job = make_job(required_skills=tuple(f"S{i}" for i in range(30)),
                       bonus_skills=(), missing_required_penalty=50.0)
        profile = make_profile(skills=(), years_experience=0.0,
                               education=EducationLevel.NONE)
        self.assertEqual(score_candidate(profile, job).score, 0.0)

    def test_case_insensitive_skill_match(self):
        profile = make_profile(skills=("python", "sql"))
        result = score_candidate(profile, make_job())
        self.assertEqual(result.missing_required, ())

    def test_reasons_mention_missing_and_years(self):
        profile = make_profile(skills=("Python",), years_experience=1.0)
        result = score_candidate(profile, make_job())
        joined = " ".join(result.reasons)
        self.assertIn("Missing required skills: SQL", joined)
        self.assertIn("below minimum", joined)

    def test_reasons_mention_matched(self):
        result = score_candidate(make_profile(), make_job())
        joined = " ".join(result.reasons)
        self.assertIn("Matched required skills: Python, SQL", joined)
        self.assertIn("Matched bonus skills: Docker", joined)
        self.assertIn("meets minimum", joined)


class TestGradeForScore(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(grade_for_score(100.0), "A")
        self.assertEqual(grade_for_score(80.0), "A")
        self.assertEqual(grade_for_score(79.99), "B")
        self.assertEqual(grade_for_score(60.0), "B")
        self.assertEqual(grade_for_score(59.99), "C")
        self.assertEqual(grade_for_score(0.0), "C")

    def test_custom_thresholds(self):
        self.assertEqual(grade_for_score(90.0, a_threshold=95.0, b_threshold=70.0), "B")

    def test_invalid_thresholds(self):
        with self.assertRaises(ValueError):
            grade_for_score(50.0, a_threshold=40.0, b_threshold=60.0)


class TestJobRequirementValidation(unittest.TestCase):
    def test_weights_must_sum_to_100(self):
        with self.assertRaises(ValueError):
            JobRequirement(title="X", skill_weight=50.0)

    def test_negative_min_years(self):
        with self.assertRaises(ValueError):
            JobRequirement(title="X", min_years=-1.0)

    def test_skill_cannot_be_required_and_bonus(self):
        with self.assertRaises(ValueError):
            JobRequirement(title="X", required_skills=("Python",),
                           bonus_skills=("python",))

    def test_negative_years_profile(self):
        with self.assertRaises(ValueError):
            ResumeProfile(name="X", years_experience=-1.0)


if __name__ == "__main__":
    unittest.main()
