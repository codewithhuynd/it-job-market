
import hashlib

import pandas as pd

from src.processing.clean import STANDARD_COLUMNS


TEMPLATE_COLUMNS = ["title", "company", "location_raw", "salary_raw", "experience_raw",
                    "description", "url", "posted_date"]


def read_upload(file, filename):
    if filename.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(file)
    return pd.read_csv(file, encoding="utf-8-sig")


def make_id(title, company, location):
    text = f"{title}|{company}|{location}".lower()
    return "upload:" + hashlib.md5(text.encode("utf-8")).hexdigest()[:16]


def prepare_upload(df):
    df = df.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "title" not in df.columns:
        raise ValueError("File phải có cột 'title' (vị trí tuyển dụng)")

    df = df[[c for c in df.columns if c in STANDARD_COLUMNS]]    
    for col in ["company", "location_raw"]:
        if col not in df.columns:
            df[col] = None

  
    ids = []
    old_ids = df["external_id"] if "external_id" in df.columns else [None] * len(df)
    for old, title, company, location in zip(old_ids, df["title"], df["company"], df["location_raw"]):
        if pd.isna(old) or str(old).strip() == "":
            ids.append(make_id(title, company, location))
        else:
            ids.append("upload:" + str(old).strip())
    df["external_id"] = ids
    df["source"] = "upload"
    return df


def template_csv():
    example = pd.DataFrame([{
        "title": "Python Developer", "company": "Công ty ABC", "location_raw": "Hà Nội",
        "salary_raw": "15 - 25 triệu", "experience_raw": "2 năm",
        "description": "Yêu cầu Python, Django, SQL", "url": "", "posted_date": "2026-12-12",
    }], columns=TEMPLATE_COLUMNS)
    return example.to_csv(index=False).encode("utf-8-sig")