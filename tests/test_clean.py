
import pandas as pd
import pytest

from src.processing.clean import (classify_role, clean_jobs, extract_experience, extract_salary_from_text,
                                  is_it_job, normalize_city, normalize_level, parse_date, parse_salary)


@pytest.mark.parametrize("text, expected", [
    ("15 - 25 triệu", (15, 25)),
    ("15.000.000 - 20.000.000 VNĐ", (15, 20)),
    ("Up to $2,000", (None, 52)),            
    ("Từ 10 triệu", (10, None)),
    ("Tới 30 triệu", (None, 30)),
    ("10-15tr", (10, 15)),
    ("$1.5k - $2k", (39, 52)),
    ("Thỏa thuận", (None, None)),
    ("Negotiable", (None, None)),
    ("", (None, None)),
    (None, (None, None)),
    ("360", (None, None)),                   
    ("300 - 480 triệu/năm", (25, 40)),       
    ("Thu nhập khi đạt 100% KPI: 15 - 30 triệu", (15, 30)),  
    ("15 – 20 triệu (gross) – thử việc 2 tháng", (15, 20)),   
])
def test_parse_salary(text, expected):
    assert parse_salary(text) == expected


def test_salary_from_description_skips_13th_month():
    text = "Quyền lợi: lương tháng 13, thưởng dự án. Mức lương: 20 - 30 triệu/tháng"
    snippet, lo, hi = extract_salary_from_text(text)
    assert (lo, hi) == (20, 30)
    assert "20 - 30" in snippet


def test_salary_from_description_none():
    assert extract_salary_from_text("Môi trường trẻ trung, năng động") == (None, None, None)


@pytest.mark.parametrize("loc, city", [
    ("Tầng 5, Cầu Giấy, Ha Noi", "Hà Nội"),
    ("hà nội, hồ chí minh", "Hà Nội"),        
    ("Thu Duc City, Ho Chi Minh", "TP.HCM"),
    ("Đà Nẵng", "Đà Nẵng"),
    ("Remote", "Remote"),
    ("Bình Dương", "Tỉnh khác"),
    ("Not Specified", "Không rõ"),
    (None, "Không rõ"),
])
def test_normalize_city(loc, city):
    assert normalize_city(loc) == city


@pytest.mark.parametrize("title, exp, level", [
    ("Senior Java Developer", None, "Senior"),
    ("Thực tập sinh PHP", None, "Intern"),
    ("Tech Lead (.NET)", None, "Lead"),
    ("Java Developer", "3 năm", "Middle"),
    ("Java Developer", "Không yêu cầu", "Fresher"),
    ("Java Developer", None, "Không rõ"),
])
def test_normalize_level(title, exp, level):
    assert normalize_level(title, exp) == level


def test_extract_experience():
    assert extract_experience("Có ít nhất 3 năm kinh nghiệm với Java") == "3 năm"
    assert extract_experience("5+ years of experience in Python") == "5 năm"
    assert extract_experience("Không yêu cầu gì") is None


@pytest.mark.parametrize("title, role", [
    ("Senior Backend Developer (Python)", "Backend"),
    ("Java Developer", "Backend"),
    ("Frontend Developer (ReactJS)", "Frontend"),
    ("Fullstack Developer (Java, Angular)", "Fullstack"),
    ("React Native Developer", "Mobile"),
    ("QA Automation Engineer", "QA/Tester"),
    ("Data Engineer (SQL)", "Data/AI"),
    ("DevOps Engineer (AWS)", "DevOps/Cloud"),
    ("Business Analyst", "BA/PM"),
    ("UI/UX Designer", "UI/UX Design"),
])
def test_classify_role(title, role):
    assert classify_role(title) == role


def test_is_it_job():
    assert is_it_job("Python Developer")
    assert is_it_job("Kỹ sư phần mềm")
    assert not is_it_job("Nhân viên kinh doanh")
    assert not is_it_job("Sales Engineer (Equipment)")
    assert not is_it_job("Kỹ sư lập trình CAM")              
    assert is_it_job("Chuyên viên", category="Information Technology")
    assert is_it_job("Senior Product Engineer", category="Software Engineering")
    assert is_it_job("Senior Engineer I", category="Software Development")
    assert not is_it_job("Maps Relevance Rater - Japanese", category="QA & Testing")


def test_clean_jobs_removes_duplicates_and_non_it():
    raw = pd.DataFrame([
        {"external_id": "a", "title": "Python Developer", "company": "ABC", "location_raw": "Hà Nội",
         "salary_raw": "15 - 25 triệu", "source": "test"},
        {"external_id": "b", "title": "python  developer", "company": "abc", "location_raw": "Ha Noi",
         "salary_raw": None, "source": "test"},                    
        {"external_id": "c", "title": "Nhân viên kinh doanh", "company": "XYZ", "source": "test"},
        {"external_id": "d", "title": None, "company": "XYZ", "source": "test"},
    ])
    clean, report = clean_jobs(raw)
    assert len(clean) == 1
    assert report["bo_do_thieu_tieu_de"] == 1
    assert report["bo_do_khong_phai_cntt"] == 1
    assert report["bo_do_trung_lap"] == 1
    row = clean.iloc[0]
    assert (row["salary_min"], row["salary_max"], row["city"], row["role"]) == (15, 25, "Hà Nội", "Backend")


@pytest.mark.parametrize("value, expected", [
    ("2026-12-05", "2026-12-05"),            
    ("2026-12-05 10:30:00", "2026-12-05"),
    ("05-12-2026", "2026-12-05"),            
    ("05/12/2026", "2026-12-05"),
    ("", None), (None, None), ("abc", None),
])
def test_parse_date(value, expected):
    assert parse_date(value) == expected
