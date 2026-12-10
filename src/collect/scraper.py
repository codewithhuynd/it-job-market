
import json
import time
from urllib import robotparser
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "it-job-market-student-project/1.0"}


def allowed_by_robots(url):
    parts = urlparse(url)
    robots_url = parts.scheme + "://" + parts.netloc + "/robots.txt"
    rp = robotparser.RobotFileParser()
    rp.set_url(robots_url)
    try:
        rp.read()
    except OSError:
        return False                    
    return rp.can_fetch(HEADERS["User-Agent"], url)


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
            location = address.get("addressLocality") or address.get("addressRegion")

        
        salary_raw = None
        salary = job.get("baseSalary")
        if isinstance(salary, dict) and isinstance(salary.get("value"), dict):
            value = salary["value"]
            if value.get("minValue") or value.get("maxValue"):
                salary_raw = f"{value.get('minValue', '')} - {value.get('maxValue', '')} {salary.get('currency', '')}"

        
        description = BeautifulSoup(job.get("description") or "", "html.parser").get_text(" ", strip=True)

        return {
            "external_id": "scrape:" + url,
            "title": job.get("title"),
            "company": company,
            "location_raw": location,
            "description": description,
            "salary_raw": salary_raw,
            "posted_date": (job.get("datePosted") or "")[:10] or None,
            "url": url,
            "source": "scrape",
        }
    return None


def scrape_job_pages(urls, delay=2.0):
    results = [] 
    for url in urls:
        if not allowed_by_robots(url):
            print("[bỏ qua] robots.txt không cho phép:", url)
            continue
        try:
            html = requests.get(url, headers=HEADERS, timeout=30).text
        except requests.RequestException as e:
            print("[lỗi]", url, e)
            continue
        job = parse_job_posting_html(html, url)
        if job is not None:
            results.append(job)
        time.sleep(delay)               
    return results
