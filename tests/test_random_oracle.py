"""Randomized tests with a fixed seed.

Random candidate profiles are scored both by the library and by an
independent brute-force reference implementation written directly from
the scoring specification. Every score, grade, matched/missing skill
set, and penalty must agree exactly.

Random resume texts are also generated from known ground truth
(skills, years, education) and the parser must recover that truth.
"""

import random
import unittest

from resume_screening_kit import (
    EducationLevel,
    JobRequirement,
    ResumeProfile,
    parse_resume,
    score_candidate,
    screen_profiles,
    shortlist,
)

SEED = 20261209
SKILL_POOL = [
    "Python", "SQL", "Docker", "Kubernetes", "Excel", "React",
    "Java", "Go", "Git", "Linux", "Marketing", "Sales",
]
EDUCATIONS = list(EducationLevel)


def reference_score(profile, job):
    """Brute-force reference scoring, independent of the library code."""
    have = {s.strip().lower() for s in profile.skills}
    matched_req = [s for s in job.required_skills if s.strip().lower() in have]
    missing_req = [s for s in job.required_skills if s.strip().lower() not in have]
    matched_bonus = [s for s in job.bonus_skills if s.strip().lower() in have]

    if job.required_skills and job.bonus_skills:
        ratio = 0.7 * (len(matched_req) / len(job.required_skills)) + 0.3 * (
            len(matched_bonus) / len(job.bonus_skills)
        )
    elif job.required_skills:
        ratio = len(matched_req) / len(job.required_skills)
    elif job.bonus_skills:
        ratio = len(matched_bonus) / len(job.bonus_skills)
    else:
        ratio = 1.0
    skill_score = job.skill_weight * ratio

    if job.min_years <= 0:
        years_score = job.years_weight
    else:
        years_score = job.years_weight * min(1.0, profile.years_experience / job.min_years)

    if int(job.min_education) == 0:
        education_score = job.education_weight
    else:
        education_score = job.education_weight * min(
            1.0, int(profile.education) / int(job.min_education)
        )

    penalty = job.missing_required_penalty * len(missing_req)
    total = skill_score + years_score + education_score - penalty
    total = round(max(0.0, min(100.0, total)), 2)
    grade = "A" if total >= 80.0 else ("B" if total >= 60.0 else "C")
    return total, grade, tuple(matched_req), tuple(missing_req), tuple(matched_bonus), round(penalty, 2)


def random_job(rng):
    skills = rng.sample(SKILL_POOL, rng.randint(0, 6))
    split = rng.randint(0, len(skills)) if skills else 0
    skill_weight = rng.choice([40.0, 50.0, 60.0, 70.0])
    years_weight = rng.choice([10.0, 20.0, 30.0])
    if skill_weight + years_weight >= 100.0:
        skill_weight, years_weight = 60.0, 20.0
    return JobRequirement(
        title="Random Job",
        required_skills=tuple(skills[:split]),
        bonus_skills=tuple(skills[split:]),
        min_years=rng.choice([0.0, 1.0, 2.0, 3.0, 5.0]),
        min_education=rng.choice(EDUCATIONS),
        skill_weight=skill_weight,
        years_weight=years_weight,
        education_weight=100.0 - skill_weight - years_weight,
        missing_required_penalty=rng.choice([0.0, 3.0, 5.0, 10.0]),
    )


def random_profile(rng, index):
    return ResumeProfile(
        name=f"Candidate{index:03d}",
        skills=tuple(rng.sample(SKILL_POOL, rng.randint(0, len(SKILL_POOL)))),
        years_experience=round(rng.uniform(0, 15), 1),
        education=rng.choice(EDUCATIONS),
    )


class TestRandomOracleScoring(unittest.TestCase):
    def test_scores_match_reference(self):
        rng = random.Random(SEED)
        checked = 0
        for i in range(300):
            job = random_job(rng)
            profile = random_profile(rng, i)
            result = score_candidate(profile, job)
            exp_score, exp_grade, exp_mr, exp_missing, exp_bonus, exp_penalty = (
                reference_score(profile, job)
            )
            self.assertEqual(result.score, exp_score, f"case {i}")
            self.assertEqual(result.grade, exp_grade, f"case {i}")
            self.assertEqual(result.matched_required, exp_mr, f"case {i}")
            self.assertEqual(result.missing_required, exp_missing, f"case {i}")
            self.assertEqual(result.matched_bonus, exp_bonus, f"case {i}")
            self.assertEqual(result.penalty, exp_penalty, f"case {i}")
            self.assertTrue(0.0 <= result.score <= 100.0)
            checked += 1
        self.assertEqual(checked, 300)

    def test_batch_ordering_and_shortlist_match_reference(self):
        rng = random.Random(SEED + 1)
        job = random_job(rng)
        profiles = [random_profile(rng, i) for i in range(80)]
        scored = screen_profiles(profiles, job)
        expected = sorted(
            ((reference_score(p, job)[0], p.name) for p in profiles),
            key=lambda item: (-item[0], item[1]),
        )
        self.assertEqual(
            [(c.score, c.name) for c in scored],
            [(score, name) for score, name in expected],
        )
        top = shortlist(scored, top_n=5)
        self.assertEqual([c.name for c in top], [name for _, name in expected[:5]])


class TestRandomResumeParsing(unittest.TestCase):
    # Skills whose canonical name appears verbatim in generated text.
    TEXT_SKILLS = ["Python", "SQL", "Docker", "Excel", "React", "Java", "Git", "Linux"]
    EDU_TEXT = {
        EducationLevel.BACHELOR: "本科",
        EducationLevel.MASTER: "硕士",
        EducationLevel.PHD: "博士",
        EducationLevel.ASSOCIATE: "大专",
        EducationLevel.NONE: "",
    }

    def test_parser_recovers_ground_truth(self):
        rng = random.Random(SEED + 2)
        for i in range(120):
            skills = rng.sample(self.TEXT_SKILLS, rng.randint(0, 5))
            years = rng.randint(0, 12)
            education = rng.choice(list(self.EDU_TEXT))
            lines = [f"姓名: 候选人{i}"]
            if self.EDU_TEXT[education]:
                lines.append(f"学历: {self.EDU_TEXT[education]}")
            lines.append(f"{years}年工作经验")
            if skills:
                lines.append("技能: " + ", ".join(skills))
            lines.append(f"邮箱: cand{i}@example.com")
            profile = parse_resume("\n".join(lines))
            self.assertEqual(profile.name, f"候选人{i}", f"case {i}")
            self.assertEqual(profile.years_experience, float(years), f"case {i}")
            self.assertEqual(profile.education, education, f"case {i}")
            self.assertEqual(profile.email, f"cand{i}@example.com", f"case {i}")
            for skill in skills:
                self.assertIn(skill, profile.skills, f"case {i} skill {skill}")


if __name__ == "__main__":
    unittest.main()
