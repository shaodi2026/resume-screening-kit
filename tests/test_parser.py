import unittest

from resume_screening_kit import (
    EducationLevel,
    extract_education,
    extract_email,
    extract_name,
    extract_phone,
    extract_skills,
    extract_years_experience,
    parse_resume,
)


class TestExtractSkills(unittest.TestCase):
    def test_english_skills(self):
        skills = extract_skills("Experienced with Python, Docker and SQL.")
        self.assertIn("Python", skills)
        self.assertIn("Docker", skills)
        self.assertIn("SQL", skills)

    def test_chinese_skills(self):
        skills = extract_skills("熟悉机器学习与数据分析，具备项目管理经验。")
        self.assertIn("Machine Learning", skills)
        self.assertIn("Data Analysis", skills)
        self.assertIn("Project Management", skills)

    def test_java_not_matched_inside_javascript(self):
        skills = extract_skills("Frontend developer using JavaScript daily.")
        self.assertIn("JavaScript", skills)
        self.assertNotIn("Java", skills)

    def test_no_skills(self):
        self.assertEqual(extract_skills("Enjoys hiking and cooking."), ())

    def test_case_insensitive(self):
        self.assertIn("Python", extract_skills("PYTHON developer"))

    def test_custom_dictionary(self):
        custom = {"Welding": ("welding", "焊接")}
        self.assertEqual(extract_skills("Skilled in 焊接 work", custom), ("Welding",))


class TestExtractYears(unittest.TestCase):
    def test_chinese_explicit(self):
        self.assertEqual(extract_years_experience("拥有5年经验"), 5.0)

    def test_chinese_explicit_with_work(self):
        self.assertEqual(extract_years_experience("8年工作经验"), 8.0)

    def test_english_explicit(self):
        self.assertEqual(extract_years_experience("6 years of experience in ops"), 6.0)

    def test_english_plus(self):
        self.assertEqual(extract_years_experience("10+ years experience"), 10.0)

    def test_year_range(self):
        self.assertEqual(extract_years_experience("Engineer 2019-2023 at Acme"), 4.0)

    def test_year_range_present(self):
        self.assertEqual(
            extract_years_experience("Engineer 2021至今", current_year=2026), 5.0
        )

    def test_multiple_ranges_span(self):
        text = "Dev 2018-2020, Senior Dev 2020-2024"
        self.assertEqual(extract_years_experience(text), 6.0)

    def test_explicit_takes_priority_over_range(self):
        text = "3年经验。Engineer 2010-2024"
        self.assertEqual(extract_years_experience(text), 3.0)

    def test_no_years(self):
        self.assertEqual(extract_years_experience("Recent graduate."), 0.0)


class TestExtractEducation(unittest.TestCase):
    def test_bachelor_chinese(self):
        self.assertEqual(extract_education("本科毕业于某大学"), EducationLevel.BACHELOR)

    def test_master_chinese(self):
        self.assertEqual(extract_education("硕士学位"), EducationLevel.MASTER)

    def test_phd_chinese(self):
        self.assertEqual(extract_education("博士研究生"), EducationLevel.PHD)

    def test_bachelor_english(self):
        self.assertEqual(
            extract_education("Bachelor of Science"), EducationLevel.BACHELOR
        )

    def test_master_english(self):
        self.assertEqual(extract_education("Master's degree"), EducationLevel.MASTER)

    def test_phd_english(self):
        self.assertEqual(extract_education("PhD in Physics"), EducationLevel.PHD)

    def test_highest_wins(self):
        text = "Bachelor 2015, Master 2018, PhD 2022"
        self.assertEqual(extract_education(text), EducationLevel.PHD)

    def test_none(self):
        self.assertEqual(extract_education("Self-taught developer"), EducationLevel.NONE)


class TestExtractContacts(unittest.TestCase):
    def test_email(self):
        self.assertEqual(
            extract_email("Contact: jane.doe@example.com"), "jane.doe@example.com"
        )

    def test_no_email(self):
        self.assertIsNone(extract_email("No contact info"))

    def test_cn_mobile(self):
        self.assertEqual(extract_phone("电话 13812345678"), "13812345678")

    def test_intl_phone(self):
        self.assertEqual(extract_phone("Call +1 415 555 0132"), "+1 415 555 0132")

    def test_no_phone(self):
        self.assertIsNone(extract_phone("Reach me by email"))


class TestParseResume(unittest.TestCase):
    def test_full_resume(self):
        text = (
            "姓名: 张三\n"
            "邮箱 zhangsan@example.com，电话 13900001111\n"
            "硕士毕业，6年工作经验。熟悉 Python、机器学习与 SQL。"
        )
        profile = parse_resume(text)
        self.assertEqual(profile.name, "张三")
        self.assertEqual(profile.email, "zhangsan@example.com")
        self.assertEqual(profile.phone, "13900001111")
        self.assertEqual(profile.education, EducationLevel.MASTER)
        self.assertEqual(profile.years_experience, 6.0)
        self.assertIn("Python", profile.skills)
        self.assertIn("Machine Learning", profile.skills)
        self.assertIn("SQL", profile.skills)

    def test_name_override(self):
        profile = parse_resume("Python dev, 2 years of experience", name="Alex")
        self.assertEqual(profile.name, "Alex")

    def test_name_from_first_line(self):
        self.assertEqual(extract_name("Jane Doe\nPython developer"), "Jane Doe")

    def test_name_fallback(self):
        self.assertEqual(extract_name("12345"), "Unknown")

    def test_non_string_raises(self):
        with self.assertRaises(TypeError):
            parse_resume(123)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
