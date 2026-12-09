
import argparse
import json

from src.auth import ensure_default_users
from src.collect import api_client
from src.collect.load_dataset import FILE_SOURCES, download_vietjobs
from src.config import DB_PATH, PROCESSED_DIR
from src.db.connection import get_conn, init_db
from src.db.repository import JobRepository
from src.processing.clean import clean_jobs, norm_key
from src.processing.skills import extract_skills


def process_and_store(conn, raw_df, source, note="", it_only=True):
    repo = JobRepository(conn)
    run_id = repo.start_run(source, note)          
    try:
        
        clean, report = clean_jobs(raw_df, it_only=it_only)

        
        existing_keys = set()
        rows = conn.execute("SELECT j.title, c.name FROM jobs j JOIN companies c ON c.id = j.company_id")
        for title, company in rows:
            existing_keys.add(norm_key(title) + "|" + norm_key(company))

        keep = []
        for title, company in zip(clean["title"], clean["company"]):
            key = norm_key(title) + "|" + norm_key(company)
            is_duplicate = key in existing_keys and company != "Không rõ"
            keep.append(not is_duplicate)
        report["trung_voi_nguon_khac"] = keep.count(False)
        clean = clean.loc[keep]          

        
        skills_list = []
        for row in clean.itertuples():
            text = f"{row.title or ''} {row.description or ''} {row.extra_skills or ''}"
            skills_list.append(extract_skills(text))
        clean["skills"] = skills_list

        
        n_new, n_dup = repo.upsert_many(clean, run_id)
        n_dup = n_dup + report["trung_voi_nguon_khac"]
        report["nguon"] = source
        report["so_tin_moi"] = n_new
        report["so_tin_da_co"] = n_dup
        repo.finish_run(run_id, n_fetched=len(raw_df), n_kept=len(clean), n_new=n_new, n_duplicate=n_dup)

        
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        clean.drop(columns=["description"]).to_csv(PROCESSED_DIR / f"{source}_clean.csv",
                                                   index=False, encoding="utf-8-sig")
        return report

    except Exception as e:
        
        repo.finish_run(run_id, n_fetched=len(raw_df), status=f"error: {e}")
        raise


def build_database(reset=False, verbose=True):
    
    if reset and DB_PATH.exists():
        DB_PATH.unlink()                           

    conn = get_conn()
    init_db(conn)
    ensure_default_users(conn)

    reports = []
    for name, load_function in FILE_SOURCES.items():
        raw = load_function()
        report = process_and_store(conn, raw, name, note="nạp từ file data/raw")
        reports.append(report)
        if verbose:
            print(f"[{name}] {report['so_dong_ban_dau']} dòng -> {report['so_dong_sau_lam_sach']} sau làm sạch, "
                  f"{report['so_tin_moi']} tin mới, {report['ty_le_co_luong']}% có lương")

    
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_DIR / "quality_report.json", "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2)

    conn.close()
    return reports


def fetch_api(tag=""):
    conn = get_conn()
    init_db(conn)
    repo = JobRepository(conn)
    reports = []

    for name in ["jobicy", "remotive"]:
        try:
            if name == "jobicy":
                df = api_client.fetch_jobicy(tag=tag)
            else:
                df = api_client.fetch_remotive(search=tag)
            reports.append(process_and_store(conn, df, name, note=f"API, từ khóa='{tag}'"))
        except Exception as e:
            
            run_id = repo.start_run(name, f"API, từ khóa='{tag}'")
            repo.finish_run(run_id, status=f"error: {type(e).__name__}")
            reports.append({"nguon": name, "loi": str(e)})

    conn.close()
    return reports


def main():
    parser = argparse.ArgumentParser(description="Nạp dữ liệu việc làm CNTT vào SQLite")
    parser.add_argument("--reset", action="store_true", help="xóa CSDL cũ và nạp lại")
    parser.add_argument("--download-vietjobs", action="store_true", help="tải bản đầy đủ VietJobs")
    parser.add_argument("--api", action="store_true", help="lấy thêm tin từ API Jobicy + Remotive")
    parser.add_argument("--tag", default="", help="từ khóa khi gọi API, ví dụ python")
    args = parser.parse_args()

    if args.download_vietjobs:
        print("Đang tải VietJobs từ HuggingFace ...")
        print("Đã lưu:", download_vietjobs())

    need_build = args.reset or args.download_vietjobs or not args.api or not DB_PATH.exists()
    if need_build:
        build_database(reset=args.reset)

    if args.api:
        for report in fetch_api(args.tag):
            print(report)


if __name__ == "__main__":
    main()
