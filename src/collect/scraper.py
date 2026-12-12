
import json
import re
import time
from datetime import date, datetime
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

from src.config import RAW_DIR

HEADERS = {"User-Agent": "it-job-market-student-project/1.0"}
SCRAPE_SAVE_DIR = RAW_DIR / "scrape"


SITES = {
    "itviec": {"sitemap": "https://itviec.com/twinnings_jobs_desc_vn.xml", "it_site": True},
    "topdev": {"sitemap": "https://topdev.vn/sitemap-jobs.xml", "it_site": False},
}

_robots_cache = {}


def allowed_by_robots(url):
    parts = urlparse(url)
    host = parts.scheme + "://" + parts.netloc
    if host not in _robots_cache:
        try:
            response = requests.get(host + "/robots.txt", headers=HEADERS, timeout=15)
        except requests.RequestException:
            return False                          
        rp = robotparser.RobotFileParser()
        if response.status_code in (401, 403):
            rp.disallow_all = True               
        elif response.status_code >= 400:
            rp.allow_all = True                  
        else:
            rp.parse(response.text.splitlines())
        _robots_cache[host] = rp
    return _robots_cache[host].can_fetch(HEADERS["User-Agent"], url)


def find_job_posting(data):
    if isinstance(data, list):
        items = data
    elif "@graph" in data:
        items = data["@graph"]
    else:
        items = [data]
    for item in items:
        if isinstance(item, dict) and item.get("@type") == "JobPosting":
            return item
    return None


def parse_job_posting_html(html, url=""):
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or "")
        except json.JSONDecodeError:
            continue
        job = find_job_posting(data)
        if job is None:
            continue

        company = None
        if isinstance(job.get("hiringOrganization"), dict):
            company = job["hiringOrganization"].get("name")

        
        location = None
        place = job.get("jobLocation")
        if isinstance(place, list) and len(place) > 0:
            place = place[0]
        if isinstance(place, dict) and isinstance(place.get("address"), dict):
            address = place["address"]
            parts = [address.get("addressLocality"), address.get("addressRegion")]
            location = ", ".join(p for p in parts if p) or None

        
        salary_raw = None
        salary = job.get("baseSalary")
        if isinstance(salary, dict) and isinstance(salary.get("value"), dict):
            value = salary["value"]
            low, high = value.get("minValue"), value.get("maxValue")
            if low is None and high is None and isinstance(value.get("value"), (int, float)):
                low = high = value["value"]
            if low or high:
                salary_raw = f"{low or ''} - {high or ''} {salary.get('currency', '')}"

        description = BeautifulSoup(job.get("description") or "", "html.parser").get_text(" ", strip=True)
        skills = job.get("skills")
        if isinstance(skills, list):
            skills = ", ".join(str(s) for s in skills)

        return {
            "external_id": "scrape:" + url,
            "title": job.get("title"),
            "company": company,
            "location_raw": location,
            "description": description,
            "salary_raw": salary_raw,
            "category_raw": job.get("industry"),
            "extra_skills": skills,
            "posted_date": (job.get("datePosted") or "")[:10] or None,
            "valid_through": (job.get("validThrough") or "")[:10] or None,
            "url": url,
            "source": "scrape",
        }
    return None


def fetch_html(url):
    response = requests.get(url, headers=HEADERS, timeout=30)
    # Trang bị chặn (403, 429...) vẫn trả về HTML, nên phải kiểm tra mã lỗi, nếu không sẽ "thành công" mà không có tin nào
    response.raise_for_status()
    return response.text


def new_stats():
    return {"so_link_sitemap": 0, "so_link_moi": 0, "robots_chan": 0, "loi_tai_trang": 0,
            "khong_co_jobposting": 0, "het_han": 0, "loi_mau": ""}


def scrape_job_pages(urls, delay=2.0, on_progress=None, stats=None):
    if stats is None:
        stats = new_stats()
    results = []
    for i, url in enumerate(urls, start=1):
        if not allowed_by_robots(url):
            print("[bỏ qua] robots.txt không cho phép:", url)
            stats["robots_chan"] += 1
        else:
            try:
                html = fetch_html(url)
            except requests.RequestException as e:
                print("[lỗi]", url, e)
                stats["loi_tai_trang"] += 1
                stats["loi_mau"] = stats["loi_mau"] or str(e)[:200]
            else:
                job = parse_job_posting_html(html, url)
                if job is None:
                    stats["khong_co_jobposting"] += 1
                else:
                    results.append(job)
            time.sleep(delay)
        # Cập nhật tiến trình cho mọi link, kể cả link lỗi, để thanh tiến trình luôn chạy tới cuối
        if on_progress is not None:
            on_progress(i, len(urls))
    return results


def read_sitemap(url):
    if not allowed_by_robots(url):
        raise PermissionError(f"robots.txt không cho phép (hoặc không tải được robots.txt) cho {url}")
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", response.text)


def page_number(url):
    match = re.search(r"page_(\d+)", url)
    return int(match.group(1)) if match else 0


def get_job_urls(sitemap_url, limit=300, delay=2.0, skip_urls=(), stats=None):
    """Lấy tối đa `limit` link tin CHƯA có trong skip_urls (link đã có không tính vào giới hạn)."""
    skip_urls = set(skip_urls)
    links = read_sitemap(sitemap_url)
    children = [u for u in links if u.endswith(".xml")]

    urls = []
    seen = set()
    n_total = 0

    def add(page_links):
        nonlocal n_total
        for u in page_links:
            if u in seen:
                continue
            seen.add(u)
            n_total += 1
            if u not in skip_urls and len(urls) < limit:
                urls.append(u)

    if len(children) == 0:
        add(links)
    else:
        for child in sorted(children, key=page_number):
            if len(urls) >= limit:
                break
            time.sleep(delay)
            add(read_sitemap(child))

    if stats is not None:
        stats["so_link_sitemap"] = n_total
        stats["so_link_moi"] = len(urls)
    return urls


def scrape_site(name, limit=300, skip_urls=(), delay=2.0, on_progress=None, stats=None):
    if stats is None:
        stats = new_stats()
    site = SITES[name]
    skip_urls = set(skip_urls)
    new_urls = get_job_urls(site["sitemap"], limit=limit, delay=delay, skip_urls=skip_urls, stats=stats)
    new_urls = [u for u in new_urls if u not in skip_urls]
    print(f"[{name}] đã đọc {stats['so_link_sitemap']} link trong sitemap, {len(new_urls)} link chưa có trong CSDL")
    if on_progress is not None:
        on_progress(0, len(new_urls))

    today = date.today().isoformat()
    jobs = []
    for job in scrape_job_pages(new_urls, delay=delay, on_progress=on_progress, stats=stats):
        if job["valid_through"] and job["valid_through"] < today:
            stats["het_han"] += 1
            continue                              
        job["source"] = "scrape_" + name
        if not site["it_site"]:
            job["category_raw"] = None
        jobs.append(job)
    return jobs


def save_scrape(name, jobs):
    SCRAPE_SAVE_DIR.mkdir(parents=True, exist_ok=True)
    path = SCRAPE_SAVE_DIR / f"{name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(jobs, f, ensure_ascii=False, indent=2)
    return path


def load_scrape_saved(name, folder=SCRAPE_SAVE_DIR):
    tables = []
    for file in sorted(Path(folder).glob(f"{name}_*.json")):
        with open(file, encoding="utf-8") as f:
            tables.append(pd.DataFrame(json.load(f)))
    if len(tables) == 0:
        return pd.DataFrame(columns=["external_id", "title", "url", "source"])
    result = pd.concat(tables, ignore_index=True)
    return result.drop_duplicates(subset=["external_id"], keep="last")