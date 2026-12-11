
import hashlib
import json
from pathlib import Path

import pandas as pd
from src.collect.api_client import API_SAVE_DIR, parse_jobicy, parse_remotive
from src.collect.scraper import load_scrape_saved
from src.config import RAW_DIR, USD_TO_VND

IT_JOB_POSTING_CSV = RAW_DIR / "it_job_posting.csv"
JOBSCRAPER_CSV = RAW_DIR / "jobscraper_jobs.csv"
VIETJOBS_SAMPLE_CSV = RAW_DIR / "vietjobs_sample.csv"
VIETJOBS_FULL_CSV = RAW_DIR / "vietjobs_full.csv"     


def make_id(text):
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:16]


def join_skill_lists(*values):
    parts = []
    for v in values:
        if v is None or pd.isna(v):
            continue
        text = str(v).strip("[]").replace("'", "")
        if text != "":
            parts.append(text)
    return ", ".join(parts)



def load_it_job_posting(path=IT_JOB_POSTING_CSV):
    raw = pd.read_csv(path)
    rows = []
    for r in raw.itertuples():
        location = r.location if r.city == "Not Specified" else r.city
        rows.append({
            "external_id": "it_job_posting:" + str(r.job_url),
            "title": r.title,
            "company": r.company,
            "location_raw": location,
            "description": r.description,
            "salary_raw": None,                      
            "salary_min": None,
            "salary_max": None,
            "experience_raw": None,
            "category_raw": "Information Technology",  
            "extra_skills": join_skill_lists(r.main_programming_languages, r.key_technologies),
            "url": r.job_url,
            "posted_date": None,
            "source": "it_job_posting",
        })
    return pd.DataFrame(rows)



def convert_jobscraper_salary(low, high, currency, period):
    if pd.isna(low) and pd.isna(high):
        return None, None, None
    raw_text = f"{low} - {high} {currency}/{period}"

    if not isinstance(period, str):
        period = "MONTH"
    period = period.upper()
    if period == "DAY" or period == "HOUR":
        return None, None, raw_text       
    if currency == "USD":
        factor = USD_TO_VND / 1_000_000   
    else:
        factor = 1 / 1_000_000            
    if period == "YEAR":
        factor = factor / 12

    low_value = None if pd.isna(low) else round(float(low) * factor, 1)
    high_value = None if pd.isna(high) else round(float(high) * factor, 1)
    return low_value, high_value, raw_text


def load_jobscraper(path=JOBSCRAPER_CSV):
    raw = pd.read_csv(path)
    rows = []
    for r in raw.itertuples():
        low, high, raw_text = convert_jobscraper_salary(r.min_salary, r.max_salary, r.currency, r.pay_period)
        url = r.job_posting_url if not pd.isna(r.job_posting_url) else r.job_id
        website = r.source_website if isinstance(r.source_website, str) else "web"
        rows.append({
            "external_id": "jobscraper:" + str(url),
            "title": r.title,
            "company": r.company_id,                  
            "location_raw": r.location,
            "description": r.description,
            "salary_raw": raw_text,
            "salary_min": low,
            "salary_max": high,
            "experience_raw": r.formatted_experience_level,
            "category_raw": None,                     
            "extra_skills": r.skills_desc,
            "url": r.job_posting_url,
            "posted_date": r.listed_time,             
            "source": "jobscraper_" + website.lower(),
        })
    return pd.DataFrame(rows)



def load_vietjobs(path=None):
    if path is None:
        if VIETJOBS_FULL_CSV.exists():
            path = VIETJOBS_FULL_CSV
        else:
            path = VIETJOBS_SAMPLE_CSV
    raw = pd.read_csv(path)

    rows = []
    for _, r in raw.iterrows():
        description = str(r.get("description", "") or "") + "\n" + str(r.get("requirements_text", "") or "")
        rows.append({
            "external_id": "vietjobs:" + make_id(f"{r['job_title']}|{r['location']}|{description[:300]}"),
            "title": r["job_title"],
            "company": None,                          
            "location_raw": r["location"],
            "description": description,
            "salary_raw": r["salary"],
            "salary_min": r["salary_min"],            
            "salary_max": r["salary_max"],
            "experience_raw": r["experience_required"],
            "category_raw": r["category"],
            "extra_skills": join_skill_lists(r["technical_skills"]),
            "url": None,
            "posted_date": None,
            "source": "vietjobs",
        })
    return pd.DataFrame(rows, columns=["external_id", "title", "company", "location_raw", "description",
                                       "salary_raw", "salary_min", "salary_max", "experience_raw",
                                       "category_raw", "extra_skills", "url", "posted_date", "source"])


def download_vietjobs(repo_id="dinhieufam/VietJobs"):
    from huggingface_hub import snapshot_download

    folder = Path(snapshot_download(repo_id=repo_id, repo_type="dataset", local_dir=RAW_DIR / "vietjobs_hf"))
    tables = []
    for file in folder.rglob("*"):
        if file.suffix == ".csv":
            table = pd.read_csv(file)
        elif file.suffix == ".parquet":
            table = pd.read_parquet(file)
        elif file.suffix == ".json":
            table = pd.read_json(file)
        elif file.suffix == ".jsonl":
            table = pd.read_json(file, lines=True)
        else:
            continue
        if "job_title" in table.columns:          
            tables.append(table)

    if len(tables) == 0:
        raise RuntimeError(f"Không tìm thấy file có cột job_title trong {folder}. Hãy mở thư mục và kiểm tra.")
    full = pd.concat(tables, ignore_index=True).drop_duplicates()

    from src.processing.clean import is_it_job
    keep = []
    for title, category in zip(full["job_title"], full["category"]):
        keep.append(is_it_job(title, category))
    it_jobs = full.loc[keep]
    print(f"VietJobs: {len(full)} tin, giữ lại {len(it_jobs)} tin CNTT")

    it_jobs.to_csv(VIETJOBS_FULL_CSV, index=False, encoding="utf-8-sig")
    return VIETJOBS_FULL_CSV



API_PARSERS = {"jobicy": parse_jobicy, "remotive": parse_remotive}


def load_api_saved(source, folder=API_SAVE_DIR):
    
    parse = API_PARSERS[source]
    tables = []
    for file in sorted(Path(folder).glob(f"{source}_*.json")):
        with open(file, encoding="utf-8") as f:
            tables.append(parse(json.load(f)))

    columns = ["external_id", "title", "company", "location_raw", "description", "salary_raw",
               "salary_min", "salary_max", "experience_raw", "category_raw", "extra_skills",
               "url", "posted_date", "source"]
    if len(tables) == 0:
        return pd.DataFrame(columns=columns)     
    result = pd.concat(tables, ignore_index=True)
    result = result.drop_duplicates(subset=["external_id"])  
    return result



FILE_SOURCES = {
    "it_job_posting": load_it_job_posting,
    "jobscraper": load_jobscraper,
    "vietjobs": load_vietjobs,
    
    "jobicy": lambda: load_api_saved("jobicy"),
    "remotive": lambda: load_api_saved("remotive"),
    "scrape_itviec": lambda: load_scrape_saved("itviec"),
    "scrape_topdev": lambda: load_scrape_saved("topdev"),
}