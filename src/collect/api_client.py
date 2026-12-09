
import html
import json
import re
from datetime import datetime

import pandas as pd
import requests

from src.config import RAW_DIR

JOBICY_URL = "https://jobicy.com/api/v2/remote-jobs"
REMOTIVE_URL = "https://remotive.com/api/remote-jobs"
API_SAVE_DIR = RAW_DIR / "api"
HEADERS = {"User-Agent": "it-job-market-student-project/1.0"}


def remove_html(text):
    if text is None:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)       
    text = html.unescape(text)                 
    text = re.sub(r"\s+", " ", text)           
    return text.strip()


def save_json(name, data):
    API_SAVE_DIR.mkdir(parents=True, exist_ok=True)
    time_text = datetime.now().strftime("%Y%m%d_%H%M%S")
    with open(API_SAVE_DIR / f"{name}_{time_text}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)



def parse_jobicy(data):
    rows = []
    for job in data.get("jobs", []):
        low = job.get("salaryMin") or job.get("annualSalaryMin")
        high = job.get("salaryMax") or job.get("annualSalaryMax")
        currency = job.get("salaryCurrency") or "USD"
        salary_raw = None
        if low or high:
            salary_raw = f"{low} - {high} {currency}"
            if job.get("annualSalaryMin") or str(job.get("salaryPeriod", "")).lower().startswith("year"):
                salary_raw = salary_raw + " /year"

        industry = job.get("jobIndustry") or []
        if isinstance(industry, list):
            industry = ", ".join(industry)

        rows.append({
            "external_id": "jobicy:" + str(job.get("id") or job.get("url")),
            "title": job.get("jobTitle"),
            "company": job.get("companyName"),
            "location_raw": "Remote",
            "description": remove_html(job.get("jobDescription") or job.get("jobExcerpt")),
            "salary_raw": salary_raw,
            "salary_min": None,
            "salary_max": None,
            "experience_raw": job.get("jobLevel"),       
            "category_raw": industry,
            "extra_skills": None,
            "url": job.get("url"),
            "posted_date": (job.get("pubDate") or "")[:10] or None,
            "source": "jobicy",
        })
    return pd.DataFrame(rows)


def fetch_jobicy(tag="", count=100, industry="dev"):
    params = {"count": count}
    if tag:
        params["tag"] = tag
    if industry:
        params["industry"] = industry

    response = requests.get(JOBICY_URL, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()                  
    data = response.json()
    save_json("jobicy", data)
    return parse_jobicy(data)



def parse_remotive(data):
    rows = []
    for job in data.get("jobs", []):
        rows.append({
            "external_id": "remotive:" + str(job.get("id") or job.get("url")),
            "title": job.get("title"),
            "company": job.get("company_name"),
            "location_raw": "Remote",
            "description": remove_html(job.get("description")),
            "salary_raw": job.get("salary") or None,
            "salary_min": None,
            "salary_max": None,
            "experience_raw": None,
            "category_raw": job.get("category"),
            "extra_skills": ", ".join(job.get("tags") or []),
            "url": job.get("url"),
            "posted_date": (job.get("publication_date") or "")[:10] or None,
            "source": "remotive",
        })
    return pd.DataFrame(rows)


def fetch_remotive(search="", limit=100):
    params = {"limit": limit}
    if search:
        params["search"] = search
    response = requests.get(REMOTIVE_URL, params=params, headers=HEADERS, timeout=30)
    response.raise_for_status()
    data = response.json()
    save_json("remotive", data)
    return parse_remotive(data)
