from pathlib import Path
from urllib import robotparser

from src.collect.scraper import allowed_by_robots, parse_job_posting_html

FIXTURE = Path(__file__).parent / "fixtures" / "job_posting.html"


def test_parse_job_posting_html():
    html = FIXTURE.read_text(encoding="utf-8")
    job = parse_job_posting_html(html, url="https://example.com/job/1")

    assert job["title"] == "Python Developer"
    assert job["company"] == "Công ty ABC"
    assert job["location_raw"] == "Hà Nội"
    assert job["salary_raw"] == "15000000 - 25000000 VND"
    assert job["posted_date"] == "2026-12-01"
    assert job["description"] == "Yêu cầu Python và SQL"
    assert job["external_id"] == "scrape:https://example.com/job/1"


def test_parse_page_without_job_posting():
    assert parse_job_posting_html("<html><body>Không có tin</body></html>") is None


def test_robots_unreachable_means_not_allowed(monkeypatch):
    def fail(self):
        raise OSError("không kết nối được")
    monkeypatch.setattr(robotparser.RobotFileParser, "read", fail)
    assert allowed_by_robots("https://example.com/job/1") is False