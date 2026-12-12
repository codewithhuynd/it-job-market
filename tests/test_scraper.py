import json
from pathlib import Path

import pandas as pd
import pytest
import requests

from src.collect import scraper
from src.collect.scraper import allowed_by_robots, parse_job_posting_html

FIXTURE = Path(__file__).parent / "fixtures" / "job_posting.html"


class FakeResponse:
    def __init__(self, text="", status_code=200):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)


@pytest.fixture(autouse=True)
def clear_robots_cache():
    scraper._robots_cache.clear()          
    yield
    scraper._robots_cache.clear()


def page_html(job):
    return f'<html><script type="application/ld+json">{json.dumps(job)}</script></html>'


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


def test_parse_itviec_style_page():
    html = page_html({
        "@type": "JobPosting", "title": "Data Engineer", "industry": "Information Technology",
        "skills": "SQL, Python", "datePosted": "2026-12-03", "validThrough": "2027-01-07",
        "jobLocation": [{"address": {"addressLocality": "Quận 7", "addressRegion": "Hồ Chí Minh"}}],
        "baseSalary": {"currency": "USD", "value": {"value": "You'll love it"}},
    })
    job = parse_job_posting_html(html, url="https://itviec.com/viec-lam-it/x")
    assert job["location_raw"] == "Quận 7, Hồ Chí Minh"
    assert job["salary_raw"] is None                 
    assert job["extra_skills"] == "SQL, Python"
    assert job["category_raw"] == "Information Technology"
    assert job["valid_through"] == "2027-01-07"


def test_parse_page_without_job_posting():
    assert parse_job_posting_html("<html><body>Không có tin</body></html>") is None


def test_robots_unreachable_means_not_allowed(monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError("không kết nối được")
    monkeypatch.setattr(scraper.requests, "get", fail)
    assert allowed_by_robots("https://example.com/job/1") is False


def test_robots_rules_are_respected(monkeypatch):
    seen = {}

    def fake_get(url, headers=None, timeout=None):
        seen["user_agent"] = headers["User-Agent"]
        return FakeResponse("User-agent: *\nDisallow: /private/\n")
    monkeypatch.setattr(scraper.requests, "get", fake_get)
    assert allowed_by_robots("https://example.com/viec-lam/1") is True
    assert allowed_by_robots("https://example.com/private/cv") is False
    assert seen["user_agent"] == scraper.HEADERS["User-Agent"]   


def test_robots_403_means_not_allowed(monkeypatch):
    monkeypatch.setattr(scraper.requests, "get", lambda *a, **k: FakeResponse("", 403))
    assert allowed_by_robots("https://example.com/job/1") is False


def test_get_job_urls_reads_sitemap_index(monkeypatch):
    sitemaps = {
        "https://example.com/sitemap.xml":
            "<sitemapindex><sitemap><loc>https://example.com/jobs_page_2.xml</loc></sitemap>"
            "<sitemap><loc>https://example.com/jobs_page_1.xml</loc></sitemap></sitemapindex>",
        "https://example.com/jobs_page_1.xml": "<urlset><url><loc>https://example.com/job/3</loc></url>"
                                               "<url><loc>https://example.com/job/2</loc></url></urlset>",
        "https://example.com/jobs_page_2.xml": "<urlset><url><loc>https://example.com/job/1</loc></url></urlset>",
    }
    monkeypatch.setattr(scraper, "allowed_by_robots", lambda url: True)
    monkeypatch.setattr(scraper.requests, "get", lambda url, **k: FakeResponse(sitemaps[url]))
    urls = scraper.get_job_urls("https://example.com/sitemap.xml", limit=2, delay=0)
    assert urls == ["https://example.com/job/3", "https://example.com/job/2"]   


def test_scrape_site_skips_known_and_expired(monkeypatch):
    pages = {
        "https://topdev.vn/a": page_html({"@type": "JobPosting", "title": "Java Dev", "industry": "IT"}),
        "https://topdev.vn/b": page_html({"@type": "JobPosting", "title": "Old Job", "validThrough": "2020-01-01"}),
        "https://topdev.vn/c": page_html({"@type": "JobPosting", "title": "Known Job"}),
    }
    monkeypatch.setattr(scraper, "get_job_urls", lambda *a, **k: list(pages))
    monkeypatch.setattr(scraper, "allowed_by_robots", lambda url: True)
    monkeypatch.setattr(scraper, "fetch_html", lambda url: pages[url])

    jobs = scraper.scrape_site("topdev", skip_urls={"https://topdev.vn/c"}, delay=0)
    assert [j["title"] for j in jobs] == ["Java Dev"]
    assert jobs[0]["source"] == "scrape_topdev"
    assert jobs[0]["category_raw"] is None           


def test_save_and_load_scrape(tmp_path, monkeypatch):
    monkeypatch.setattr(scraper, "SCRAPE_SAVE_DIR", tmp_path)
    jobs = [{"external_id": "scrape:u1", "title": "Dev A", "source": "scrape_itviec"}]
    scraper.save_scrape("itviec", jobs)
    loaded = scraper.load_scrape_saved("itviec", folder=tmp_path)
    assert loaded["title"].tolist() == ["Dev A"]
    empty = scraper.load_scrape_saved("topdev", folder=tmp_path)
    assert len(empty) == 0 and "url" in empty.columns


def test_scraped_jobs_go_through_pipeline():
    from src.db.connection import get_conn, init_db
    from src.pipeline import process_and_store

    conn = get_conn(":memory:")
    init_db(conn)
    df = pd.DataFrame([
        {"external_id": "scrape:1", "title": "Trainee - Analytics Engineering", "company": "MoMo",
         "location_raw": "Quận 7, Hồ Chí Minh", "category_raw": "Information Technology",
         "extra_skills": "SQL", "source": "scrape_itviec", "url": "https://itviec.com/1"},
        {"external_id": "scrape:2", "title": "Product Marketing Manager", "company": "Raon",
         "location_raw": "Hồ Chí Minh", "category_raw": None, "source": "scrape_topdev",
         "url": "https://topdev.vn/2"},
    ])
    report = process_and_store(conn, df, "scrape_test")
    assert report["so_tin_moi"] == 1                 
    row = conn.execute("SELECT city FROM jobs").fetchone()
    assert row["city"] == "TP.HCM"
    conn.close()

def test_get_job_urls_limit_counts_only_new_links(monkeypatch):
    sitemap = "".join(f"<url><loc>https://example.com/job/{i}</loc></url>" for i in range(5))
    monkeypatch.setattr(scraper, "allowed_by_robots", lambda url: True)
    monkeypatch.setattr(scraper.requests, "get", lambda url, **k: FakeResponse(sitemap))
    stats = scraper.new_stats()
    urls = scraper.get_job_urls("https://example.com/sitemap.xml", limit=2, delay=0,
                                skip_urls={"https://example.com/job/0", "https://example.com/job/1"}, stats=stats)
    assert urls == ["https://example.com/job/2", "https://example.com/job/3"]
    assert stats["so_link_sitemap"] == 5 and stats["so_link_moi"] == 2


def test_blocked_pages_are_counted_not_silently_dropped(monkeypatch):
    monkeypatch.setattr(scraper, "allowed_by_robots", lambda url: True)
    monkeypatch.setattr(scraper.requests, "get", lambda url, **k: FakeResponse("<html>Access denied</html>", 403))
    progress = []
    stats = scraper.new_stats()
    jobs = scraper.scrape_job_pages(["https://example.com/a", "https://example.com/b"], delay=0,
                                    on_progress=lambda d, t: progress.append(d), stats=stats)
    assert jobs == []
    assert stats["loi_tai_trang"] == 2 and "403" in stats["loi_mau"]
    assert progress == [1, 2]
