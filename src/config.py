from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT_DIR / "data"
RAW_DIR = DATA_DIR / "raw"              
PROCESSED_DIR = DATA_DIR / "processed"  
DB_PATH = DATA_DIR / "jobs.db"          
SCHEMA_PATH = ROOT_DIR / "src" / "db" / "schema.sql"
TEMPLATE_DIR = ROOT_DIR / "templates"


USD_TO_VND = 26_000


SALARY_MIN_VALID = 3
SALARY_MAX_VALID = 300


LEVEL_ORDER = ["Intern", "Fresher", "Junior", "Middle", "Senior", "Lead", "Manager", "Không rõ"]


MAIN_CITIES = ["Hà Nội", "TP.HCM", "Đà Nẵng", "Remote", "Tỉnh khác", "Không rõ"]
