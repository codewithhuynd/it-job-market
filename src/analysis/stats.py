import numpy as np
import pandas as pd

REMOTE_SOURCES = ("jobicy", "remotive")

def add_market(df):
    df = df.copy()
    df["market"] = np.where(df["source"].isin(REMOTE_SOURCES), "Remote quốc tế", "Việt Nam")
    return df


def filter_market(df, market):
    """market là "Việt Nam", "Remote quốc tế" hoặc "Tất cả"."""
    if market == "Tất cả":
        return df
    df = add_market(df)
    return df[df["market"] == market]


def add_salary_mid(df):
    df = df.copy()
    df["salary_mid"] = df[["salary_min", "salary_max"]].mean(axis=1)
    return df


def overview(df):
    salary = add_salary_mid(df)["salary_mid"].dropna()
    n_jobs = len(df)
    return {
        "n_jobs": n_jobs,
        "n_companies": df["company"].nunique(),
        "median_salary": float(salary.median()) if len(salary) > 0 else None,
        "pct_with_salary": round(len(salary) / n_jobs * 100, 1) if n_jobs > 0 else 0.0,
    }


def count_by(df, column, top=10):
    counts = df[column].fillna("Không rõ").value_counts().head(top)
    return counts.rename_axis(column).reset_index(name="so_tin")


def salary_by(df, column, min_count=5):
    data = add_salary_mid(df).dropna(subset=["salary_mid"])
    result = data.groupby(column)["salary_mid"].agg(luong_trung_vi="median", so_tin="count").reset_index()
    result = result[result["so_tin"] >= min_count]
    return result.sort_values("luong_trung_vi", ascending=False).reset_index(drop=True)


def top_skills(skills_df, n_jobs, n=20):
    """skills_df có cột job_id, skill. n_jobs là tổng số tin để tính phần trăm."""
    counts = skills_df.groupby("skill")["job_id"].nunique().sort_values(ascending=False).head(n)
    result = counts.rename_axis("skill").reset_index(name="so_tin")
    result["phan_tram"] = (result["so_tin"] / n_jobs * 100).round(1) if n_jobs > 0 else 0.0
    return result


def skills_by_role(jobs_df, skills_df, n=5):
    data = skills_df.merge(jobs_df[["id", "role"]], left_on="job_id", right_on="id")
    counts = data.groupby(["role", "skill"]).size().reset_index(name="so_tin")
    counts = counts.sort_values(["role", "so_tin", "skill"], ascending=[True, False, True])
    return counts.groupby("role").head(n).reset_index(drop=True)


def salary_by_skill(jobs_df, skills_df, min_count=10):
    jobs = add_salary_mid(jobs_df).dropna(subset=["salary_mid"])
    data = skills_df.merge(jobs[["id", "salary_mid"]], left_on="job_id", right_on="id")
    result = data.groupby("skill")["salary_mid"].agg(luong_trung_vi="median", so_tin="count").reset_index()
    result = result[result["so_tin"] >= min_count]
    return result.sort_values("luong_trung_vi", ascending=False).reset_index(drop=True)


def jobs_by_month(df):
    dates = pd.to_datetime(df["posted_date"], errors="coerce").dropna()
    counts = dates.dt.to_period("M").astype(str).value_counts().sort_index()
    return counts.rename_axis("thang").reset_index(name="so_tin")