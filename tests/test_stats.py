import pandas as pd
import pytest

from src.analysis import stats
from src.report import render_report


@pytest.fixture
def jobs():
    return pd.DataFrame({
        "id": [1, 2, 3, 4, 5, 6],
        "company": ["A", "A", "B", "C", "D", "E"],
        "source": ["vietjobs", "vietjobs", "it_job_posting", "it_job_posting", "jobicy", "remotive"],
        "city": ["Hà Nội", "Hà Nội", "TP.HCM", "TP.HCM", "Remote", "Remote"],
        "role": ["Backend", "Backend", "Frontend", "Backend", "Backend", "Data/AI"],
        "level": ["Junior", "Senior", "Junior", "Middle", "Senior", "Senior"],
        "salary_min": [10, 30, None, None, 50, None],
        "salary_max": [20, None, None, 25, 70, None],
        "posted_date": [None, None, None, None, "2026-11-05", "2026-12-01"],
    })


@pytest.fixture
def skills():
    return pd.DataFrame({
        "job_id": [1, 2, 4, 5, 1, 3, 5],
        "skill": ["Python", "Python", "Python", "Python", "SQL", "React", "AWS"],
    })


def test_add_market(jobs):
    market = stats.add_market(jobs)["market"].tolist()
    assert market == ["Việt Nam"] * 4 + ["Remote quốc tế"] * 2
    assert len(stats.filter_market(jobs, "Việt Nam")) == 4
    assert len(stats.filter_market(jobs, "Tất cả")) == 6


def test_add_salary_mid(jobs):
    mid = stats.add_salary_mid(jobs)["salary_mid"]
    assert mid[0] == 15          
    assert mid[1] == 30         
    assert pd.isna(mid[2])       


def test_overview(jobs):
    result = stats.overview(jobs)
    assert result == {"n_jobs": 6, "n_companies": 5, "median_salary": 27.5, "pct_with_salary": 66.7}
    vn = stats.overview(stats.filter_market(jobs, "Việt Nam"))
    assert vn["median_salary"] == 25 and vn["pct_with_salary"] == 75.0


def test_overview_empty(jobs):
    result = stats.overview(jobs.iloc[0:0])
    assert result["n_jobs"] == 0 and result["median_salary"] is None


def test_count_by(jobs):
    result = stats.count_by(jobs, "role")
    assert result.iloc[0].tolist() == ["Backend", 4]


def test_salary_by(jobs):
    result = stats.salary_by(jobs, "level", min_count=1)
    assert result.iloc[0].tolist() == ["Senior", 45.0, 2]   
    assert len(stats.salary_by(jobs, "level", min_count=2)) == 1


def test_top_skills(skills):
    result = stats.top_skills(skills, n_jobs=6)
    assert result.iloc[0].tolist() == ["Python", 4, 66.7]


def test_skills_by_role(jobs, skills):
    result = stats.skills_by_role(jobs, skills, n=1)
    top = dict(zip(result["role"], result["skill"]))
    assert top == {"Backend": "Python", "Frontend": "React"}


def test_salary_by_skill(jobs, skills):
    result = stats.salary_by_skill(jobs, skills, min_count=2)
    assert result["skill"].tolist() == ["Python"]          
    assert result.iloc[0]["luong_trung_vi"] == 27.5      


def test_jobs_by_month(jobs):
    result = stats.jobs_by_month(jobs)
    assert result["thang"].tolist() == ["2026-11", "2026-12"]
    assert result["so_tin"].tolist() == [1, 1]


def test_render_report(jobs, skills):
    html = render_report(jobs, skills, market="Tất cả")
    assert "<html" in html and "Python" in html and "27.5" in html