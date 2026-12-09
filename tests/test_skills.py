from src.processing.skills import SKILLS, extract_skills, skill_category


def test_java_not_javascript():
    skills = extract_skills("Yêu cầu JavaScript, ReactJS")
    assert "JavaScript" in skills
    assert "Java" not in skills
    assert "React" in skills


def test_java_and_spring():
    assert {"Java", "Spring"} <= set(extract_skills("Java Spring Boot developer, MySQL"))


def test_special_characters():
    skills = extract_skills("C#, .NET Core, C++ và SQL Server")
    assert {"C#", ".NET", "C++", "SQL Server"} <= set(skills)


def test_react_native_is_not_react():
    skills = extract_skills("React Native developer")
    assert "React Native" in skills
    assert "React" not in skills


def test_vietnamese_keywords():
    assert {"Tiếng Anh", "Machine Learning"} <= set(extract_skills("Tiếng Anh giao tiếp, hiểu biết học máy"))


def test_empty_text():
    assert extract_skills(None) == []
    assert extract_skills("") == []


def test_every_skill_has_category():
    assert all(skill_category(name) for name in SKILLS)
