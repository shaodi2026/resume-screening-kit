"""Plain-text resume parsing: skills, experience, education, contacts."""

from __future__ import annotations

import re

from .models import EducationLevel, ResumeProfile

# Canonical skill -> aliases (English and Chinese). Matching is
# case-insensitive for Latin text and substring-based for CJK aliases.
SKILL_DICTIONARY: dict[str, tuple[str, ...]] = {
    "Python": ("python",),
    "Java": ("java",),
    "JavaScript": ("javascript", "js"),
    "TypeScript": ("typescript", "ts"),
    "Go": ("golang", "go语言"),
    "Rust": ("rust",),
    "C++": ("c++", "cpp"),
    "SQL": ("sql", "mysql", "postgresql", "postgres"),
    "Machine Learning": ("machine learning", "机器学习", "ml"),
    "Data Analysis": ("data analysis", "数据分析"),
    "Excel": ("excel", "电子表格"),
    "Project Management": ("project management", "项目管理", "pmp"),
    "Communication": ("communication", "沟通能力", "沟通"),
    "Team Leadership": ("team leadership", "团队管理", "领导力"),
    "Sales": ("sales", "销售"),
    "Marketing": ("marketing", "市场营销", "营销"),
    "Customer Service": ("customer service", "客户服务", "客服"),
    "Accounting": ("accounting", "会计", "财务"),
    "Human Resources": ("human resources", "人力资源", "hr"),
    "Recruiting": ("recruiting", "招聘"),
    "Docker": ("docker", "容器"),
    "Kubernetes": ("kubernetes", "k8s"),
    "AWS": ("aws", "amazon web services"),
    "React": ("react", "reactjs"),
    "Vue": ("vue", "vuejs", "vue.js"),
    "Node.js": ("node.js", "nodejs", "node"),
    "Django": ("django",),
    "Flask": ("flask",),
    "Git": ("git", "github", "gitlab"),
    "Linux": ("linux",),
    "Testing": ("testing", "软件测试", "测试"),
    "UI Design": ("ui design", "ui设计", "界面设计"),
    "Product Management": ("product management", "产品管理", "产品经理"),
    "Operations": ("operations", "运营"),
    "English": ("english", "英语", "英文"),
    "Chinese": ("chinese", "中文", "汉语"),
}

_EDUCATION_PATTERNS: tuple[tuple[EducationLevel, tuple[str, ...]], ...] = (
    (EducationLevel.PHD, ("博士", "phd", "ph.d", "doctorate", "doctoral")),
    (EducationLevel.MASTER, ("硕士", "master", "m.sc", "msc", "mba", "研究生")),
    (EducationLevel.BACHELOR, ("本科", "bachelor", "b.sc", "bsc", "学士")),
    (EducationLevel.ASSOCIATE, ("大专", "专科", "associate degree", "associate")),
)

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_CN_MOBILE_RE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_INTL_PHONE_RE = re.compile(r"\+\d{1,3}[\s-]?\d{3,4}[\s-]?\d{3,4}[\s-]?\d{3,4}")
_EXPLICIT_YEARS_RES = (
    re.compile(r"(\d+(?:\.\d+)?)\s*年(?:以上)?(?:的)?(?:工作)?经验"),
    re.compile(r"(\d+(?:\.\d+)?)\s*\+\s*years?(?:\s+of)?\s+experience", re.IGNORECASE),
    re.compile(r"(\d+(?:\.\d+)?)\s*years?(?:\s+of)?\s+experience", re.IGNORECASE),
    re.compile(r"经验\s*[:：]?\s*(\d+(?:\.\d+)?)\s*年"),
)
_YEAR_RANGE_RE = re.compile(
    r"(19|20)\d{2}(?:\s*(?:[-~—至到]|to)\s*|\s*(?=至今|现在|present|now))"
    r"((?:19|20)\d{2}|present|now|至今|现在)",
    re.IGNORECASE,
)
_NAME_LABEL_RE = re.compile(r"(?:姓名|name)\s*[:：]\s*([^\n,，;；]+)", re.IGNORECASE)


def _alias_matches(alias: str, lowered_text: str) -> bool:
    if any("\u4e00" <= ch <= "\u9fff" for ch in alias):
        return alias in lowered_text
    # Latin aliases: word-boundary match to avoid e.g. "java" inside "javascript"
    # counting as Java, and "go" inside "good".
    pattern = r"(?<![a-z0-9+#.])" + re.escape(alias) + r"(?![a-z0-9+#])"
    return re.search(pattern, lowered_text) is not None


def extract_skills(
    text: str,
    skill_dictionary: dict[str, tuple[str, ...]] | None = None,
) -> tuple[str, ...]:
    """Return canonical skills found in *text*, sorted for determinism."""
    dictionary = SKILL_DICTIONARY if skill_dictionary is None else skill_dictionary
    lowered = text.lower()
    found = [
        canonical
        for canonical, aliases in dictionary.items()
        if any(_alias_matches(alias.lower(), lowered) for alias in aliases)
    ]
    return tuple(sorted(found))


def extract_years_experience(text: str, current_year: int = 2026) -> float:
    """Extract years of experience.

    Priority: explicit statements such as "5年经验" or "5 years of
    experience" (the maximum when several appear). Otherwise the span
    from the earliest start year to the latest end year across ranges
    like "2019-2023" or "2021至今". Returns 0.0 when nothing is found.
    """
    explicit: list[float] = []
    for pattern in _EXPLICIT_YEARS_RES:
        for match in pattern.finditer(text):
            explicit.append(float(match.group(1)))
    if explicit:
        return max(explicit)

    starts: list[int] = []
    ends: list[int] = []
    for match in _YEAR_RANGE_RE.finditer(text):
        whole = match.group(0)
        start = int(re.match(r"(?:19|20)\d{2}", whole).group(0))  # type: ignore[union-attr]
        end_token = match.group(2).lower()
        if end_token in {"present", "now", "至今", "现在"}:
            end = current_year
        else:
            end = int(end_token)
        if end >= start:
            starts.append(start)
            ends.append(end)
    if starts:
        return float(max(ends) - min(starts))
    return 0.0


def extract_education(text: str) -> EducationLevel:
    """Return the highest education level mentioned in *text*."""
    lowered = text.lower()
    for level, keywords in _EDUCATION_PATTERNS:
        for keyword in keywords:
            if any("\u4e00" <= ch <= "\u9fff" for ch in keyword):
                if keyword in lowered:
                    return level
            elif re.search(r"(?<![a-z])" + re.escape(keyword) + r"(?![a-z])", lowered):
                return level
    return EducationLevel.NONE


def extract_email(text: str) -> str | None:
    match = _EMAIL_RE.search(text)
    return match.group(0) if match else None


def extract_phone(text: str) -> str | None:
    match = _CN_MOBILE_RE.search(text)
    if match:
        return match.group(0)
    match = _INTL_PHONE_RE.search(text)
    return match.group(0) if match else None


def extract_name(text: str, fallback: str = "Unknown") -> str:
    """Extract a candidate name from a label or the first short line."""
    match = _NAME_LABEL_RE.search(text)
    if match:
        name = match.group(1).strip()
        if name:
            return name
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if len(stripped) <= 30 and "@" not in stripped and not any(
            ch.isdigit() for ch in stripped
        ):
            return stripped
        return fallback
    return fallback


def parse_resume(
    text: str,
    name: str | None = None,
    current_year: int = 2026,
    skill_dictionary: dict[str, tuple[str, ...]] | None = None,
) -> ResumeProfile:
    """Parse a plain-text resume into a :class:`ResumeProfile`."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    return ResumeProfile(
        name=name if name is not None else extract_name(text),
        skills=extract_skills(text, skill_dictionary),
        years_experience=extract_years_experience(text, current_year=current_year),
        education=extract_education(text),
        email=extract_email(text),
        phone=extract_phone(text),
        raw_text=text,
    )
