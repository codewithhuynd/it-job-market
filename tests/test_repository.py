import pytest

from src.auth import check_login, create_user, ensure_default_users
from src.db.connection import get_conn, init_db
from src.db.repository import Job, JobRepository


@pytest.fixture
def repo():
    conn = get_conn(":memory:")
    init_db(conn)
    yield JobRepository(conn)
    conn.close()


def test_crud_flow(repo):
    job_id = repo.add(Job(title="Python Developer", company="ABC", city="Hà Nội", role="Backend",
                          level="Junior", salary_min=15, salary_max=25, description="Django, PostgreSQL"))
    job = repo.get(job_id)
    assert job["title"] == "Python Developer" and job["company"] == "ABC"
    assert {"Python", "Django", "PostgreSQL"} <= set(job["skills"])     # tự tách kỹ năng

    repo.update(job_id, Job(title="Senior Python Developer", company="ABC", city="TP.HCM", role="Backend",
                            level="Senior", salary_min=30, salary_max=45, skills=["Python", "AWS"]))
    job = repo.get(job_id)
    assert (job["title"], job["city"], job["salary_max"]) == ("Senior Python Developer", "TP.HCM", 45)
    assert job["skills"] == ["AWS", "Python"]
    assert job["updated_at"] is not None

    assert len(repo.search("Senior")) == 1
    assert len(repo.search(cities=["Hà Nội"])) == 0
    assert len(repo.search(skills=["Python", "AWS"])) == 1
    assert len(repo.search(skills=["Python", "Java"])) == 0
    assert len(repo.search(min_salary=40)) == 1

    repo.delete(job_id)
    assert repo.get(job_id) is None
    
    assert repo.conn.execute("SELECT COUNT(*) FROM job_skills").fetchone()[0] == 0


def test_validation(repo):
    with pytest.raises(ValueError):
        repo.add(Job(title="  "))
    with pytest.raises(ValueError):
        repo.add(Job(title="Dev", salary_min=30, salary_max=10))


def test_sql_injection_is_harmless(repo):
    repo.add(Job(title="Java Developer"))
    result = repo.search("x' OR '1'='1")
    assert len(result) == 0                                  
    assert repo.conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0] == 1


def test_upsert_skips_duplicates(repo):
    import pandas as pd
    df = pd.DataFrame([{"external_id": "x:1", "title": "Dev A", "company": "C", "source": "t", "skills": ["Python"]},
                       {"external_id": "x:2", "title": "Dev B", "company": "C", "source": "t", "skills": []}])
    assert repo.upsert_many(df) == (2, 0)
    assert repo.upsert_many(df) == (0, 2)


def test_login(repo):
    create_user(repo.conn, "an", "matkhau1", "user")
    stored = repo.conn.execute("SELECT password_hash FROM users WHERE username='an'").fetchone()[0]
    assert stored != "matkhau1"                              
    assert check_login(repo.conn, "an", "matkhau1")["role"] == "user"
    assert check_login(repo.conn, "an", "sai") is None
    assert check_login(repo.conn, "khongco", "x") is None


def test_default_users(repo):
    ensure_default_users(repo.conn)
    assert check_login(repo.conn, "admin", "admin123")["role"] == "admin"