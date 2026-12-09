
import re
import unicodedata

import pandas as pd

from src.config import SALARY_MAX_VALID, SALARY_MIN_VALID, USD_TO_VND


def is_missing(value):
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def strip_accents(text):
    text = text.replace("đ", "d").replace("Đ", "D")
    result = ""
    for ch in unicodedata.normalize("NFD", text):
        if unicodedata.category(ch) != "Mn":
            result += ch
    return result


def norm_key(text):
    if is_missing(text):
        return ""
    text = strip_accents(str(text)).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)   
    return text.strip()


NEGOTIABLE_WORDS = ["thỏa thuận", "thoả thuận", "thoa thuan", "negotiable",
                    "cạnh tranh", "competitive", "attractive", "hấp dẫn"]


def to_number(token):
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", token):
        return float(token.replace(".", "").replace(",", ""))
    if re.fullmatch(r"\d{1,3}(,\d{3})+\.\d+", token):
        return float(token.replace(",", ""))
    return float(token.replace(",", "."))


def parse_salary(text):
    if is_missing(text):
        return None, None
    text = str(text).strip()
    low = text.lower()
    if text == "":
        return None, None
    for word in NEGOTIABLE_WORDS:
        if word in low:
            return None, None

    cleaned = re.sub(r"\d+([.,]\d+)?\s*%", " ", text)
    cleaned = re.sub(r"\d+\s*(tháng|months?)\b", " ", cleaned)

    tokens = re.findall(r"\d+(?:[.,]\d+)*", cleaned)
    if len(tokens) == 0:
        return None, None
    numbers = []
    for t in tokens[:2]:
        numbers.append(to_number(t))

    is_usd = "$" in text or "usd" in low
    if is_usd:
        if re.search(r"\d\s*k\b", low):                 
            numbers = [n * 1000 for n in numbers]
        numbers = [n * USD_TO_VND / 1_000_000 for n in numbers]
    elif max(numbers) >= 100_000:                       
        numbers = [n / 1_000_000 for n in numbers]
    elif max(numbers) >= 1000 and not re.search(r"\btr\b|triệu|trieu|million", low):
        numbers = [n / 1000 for n in numbers]           

    if re.search(r"/ ?(year|năm)|per year|annual|mỗi năm", low):
        numbers = [n / 12 for n in numbers]

    if len(numbers) == 2:
        low_value = min(numbers)
        high_value = max(numbers)
    elif re.search(r"up[ -]?to|tới|đến|lên đến|maximum|max", low):
        low_value, high_value = None, numbers[0]          
    elif re.search(r"từ|from|trên|minimum|min\b|\+", low):
        low_value, high_value = numbers[0], None          
    else:
        low_value, high_value = numbers[0], numbers[0]    

    low_value = check_salary(low_value)
    high_value = check_salary(high_value)
    return low_value, high_value


def check_salary(value):
    if value is None:
        return None
    if value < SALARY_MIN_VALID or value > SALARY_MAX_VALID:
        return None
    return round(value, 1)


SALARY_KEYWORDS = ["mức lương", "lương", "thu nhập", "salary", "income"]
CURRENCY_PATTERN = r"triệu|trieu|\d\s*tr\b|million|usd|\$|vnd|vnđ|đồng|\d\s*m\b"
NOT_SALARY_PATTERN = r"tháng 13|13th|thưởng|bonus|review|xét tăng|tăng lương"


def extract_salary_from_text(description):
    if is_missing(description):
        return None, None, None

    pieces = re.split(r"\n|;|\.\s|,\s", str(description))
    for piece in pieces:
        low = piece.lower()

        start = -1
        for kw in SALARY_KEYWORDS:
            pos = low.find(kw)
            if pos != -1 and (start == -1 or pos < start):
                start = pos
        if start == -1:
            continue

        sentence = piece[start:start + 120]      
        if not re.search(CURRENCY_PATTERN, sentence.lower()):
            continue                             
        if re.search(NOT_SALARY_PATTERN, sentence.lower()):
            continue                             

        low_value, high_value = parse_salary(sentence)
        if low_value is not None or high_value is not None:
            return sentence.strip(), low_value, high_value
    return None, None, None



CITY_PATTERNS = [
    ("Remote", r"remote|tu xa|wfh|work from home"),
    ("Hà Nội", r"ha noi|hanoi"),
    ("TP.HCM", r"ho chi minh|hcm|sai gon|saigon|thu duc"),
    ("Đà Nẵng", r"da nang|danang"),
]


def normalize_city(location):
    if is_missing(location):
        return "Không rõ"
    key = norm_key(location)
    if key in ["", "not specified", "nan", "none", "khong ro", "viet nam", "vietnam"]:
        return "Không rõ"

    best_city = None
    best_position = None
    for city, pattern in CITY_PATTERNS:
        match = re.search(pattern, key)
        if match:
            if best_position is None or match.start() < best_position:
                best_city = city
                best_position = match.start()

    if best_city is None:
        return "Tỉnh khác"
    return best_city


LEVEL_RULES = [
    ("Intern", r"\bintern(ship)?\b|thuc tap"),
    ("Fresher", r"\bfresher\b|moi tot nghiep|entry[ -]level"),
    ("Manager", r"\bmanager\b|\bhead of\b|truong phong|giam doc|\bdirector\b|\bcto\b"),
    ("Lead", r"\blead\b|\bleader\b|truong nhom|\bprincipal\b|\barchitect\b"),
    ("Senior", r"\bsenior\b|\bsr\b"),
    ("Middle", r"\bmiddle\b|\bmid(-level)?\b"),
    ("Junior", r"\bjunior\b|\bjr\b"),
]


def find_level_by_words(text):
    key = norm_key(text)
    if key == "":
        return None
    for level, pattern in LEVEL_RULES:
        if re.search(pattern, key):
            return level
    return None


def normalize_level(title, experience=None):
    level = find_level_by_words(title)
    if level is not None:
        return level

    level = find_level_by_words(experience)     
    if level is not None:
        return level

    exp = norm_key(experience)
    if exp == "":
        return "Không rõ"
    if "khong yeu cau" in exp or "chua co" in exp:
        return "Fresher"
    match = re.search(r"\d+", exp)
    if match is None:
        return "Không rõ"
    years = int(match.group())
    if years == 0:
        return "Fresher"
    elif years < 2:
        return "Junior"
    elif years < 5:
        return "Middle"
    else:
        return "Senior"



EXPERIENCE_PATTERN_1 = r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:năm|nam|years?|yrs?)\s*(?:kinh nghiệm|kinh nghiem|of (?:\w+ )?experience|experience)"
EXPERIENCE_PATTERN_2 = r"(?:kinh nghiệm|kinh nghiem|experience)[^\n.\d]{0,25}?(\d{1,2})\s*\+?\s*(?:năm|nam|years?)"


def extract_experience(description):
    if is_missing(description):
        return None
    text = str(description)
    match = re.search(EXPERIENCE_PATTERN_1, text, re.IGNORECASE)
    if match is None:
        match = re.search(EXPERIENCE_PATTERN_2, text, re.IGNORECASE)
    if match is None:
        return None
    years = int(match.group(1))
    if years > 15:                 
        return None
    return str(years) + " năm"


ROLE_RULES = [
    ("QA/Tester", r"\btester\b|\bqa\b|\bqc\b|\btest\b|testing|kiem thu|quality assurance|quality control"),
    ("UI/UX Design", r"\bui\b.{0,3}\bux\b|\bux\b|designer|user experience|product design"),
    ("Fullstack", r"full ?stack"),
    ("Backend", r"back ?end"),
    ("Frontend", r"front ?end|\bui developer\b|giao dien"),
    ("Mobile", r"mobile|android|\bios\b|flutter|react native|\bswift\b|kotlin"),
    ("DevOps/Cloud", r"devops|\bcloud\b|\bsre\b|system admin|sysadmin|quan tri he thong|\bnetwork\b|"
                     r"infrastructure|\bmang\b|platform engineer|van hanh|\bnoc\b|database administrator|\bdba\b"),
    ("Bảo mật", r"security|bao mat|pentest|\bsoc\b|an toan thong tin|cyber"),
    ("Data/AI", r"\bdata\b|\bai\b|machine learning|\bml\b|\bbi\b|du lieu|analytics|\bllm\b|"
                r"deep learning|computer vision|\bnlp\b"),
    ("Embedded/IoT", r"embedded|nhung|firmware|\biot\b"),
    ("Game", r"\bgame\b|unity"),
    ("BA/PM", r"business analyst|business system analyst|\bba\b|product owner|product manag|project manager|"
              r"project coordinator|\bpm\b|scrum|agile|phan tich nghiep vu|quan ly du an|quan tri du an|brse|cau noi"),
    
    ("Frontend", r"\breact\b|\breactjs\b|\bvue\b|angular"),
    ("Backend", r"\bjava\b|\bnet\b|\bphp\b|golang|\bnode\b|nodejs|python|ruby|laravel|spring|\bc\b"),
    ("IT Support", r"helpdesk|it support|ky thuat vien|technical support|\bit\b"),
    ("Software (chung)", r"software|developer|engineer|lap trinh|ky su phan mem|\bdev\b|programmer|tech lead|"
                         r"technical|architect|application|ung dung|phan mem|\berp\b|\bsap\b|cong nghe|cntt|"
                         r"giai phap|\bcto\b"),
]


def classify_role(title):
    key = norm_key(title)
    for role, pattern in ROLE_RULES:
        if re.search(pattern, key):
            return role
    return "Khác"



IT_WORDS = (r"developer|lap trinh|software|phan mem|backend|back end|frontend|front end|full ?stack|devops|"
            r"\bdata\b|\bai\b|machine learning|tester|\bqa\b|\bqc engineer|kiem thu|mobile|android|\bios\b|"
            r"\bjava\b|python|\bphp\b|golang|\bnet\b|react|nodejs|\bnode\b|\bit\b|cong nghe thong tin|cntt|"
            r"system admin|quan tri he thong|network|bao mat|security|cloud|business analyst|\bba\b|"
            r"embedded|firmware|game|\bweb\b|ui ux|blockchain|helpdesk|it support|database|\bdba\b|"
            r"solution architect|tech lead|scrum master|product owner|ky su phan mem")

NOT_IT_WORDS = (r"\bsales\b|kinh doanh|marketing|ke toan|nhan su|\bhr\b|content|photographer|"
                r"thiet ke do hoa|graphic design|giao vien|teacher|tuyen dung|recruit|\bseo\b")

MACHINE_WORDS = r"\bcam\b|\bcnc\b|\bplc\b|co khi"


def is_it_job(title, category=None):
    key = norm_key(title)

    if re.search(MACHINE_WORDS, key):
        return False
    
    if re.search(NOT_IT_WORDS, key) and not re.search(r"developer|software|data|lap trinh|phan mem", key):
        return False
    
    cat = norm_key(category)
    if cat != "" and re.search(r"cong nghe|information technology|phan mem|\bit\b|cntt|ky thuat so|"
                               r"software engineering|software development", cat):
        return True
    
    return re.search(IT_WORDS, key) is not None



def parse_date(value):
 
    if is_missing(value):
        return None
    text = str(value).strip()
    if text == "":
        return None

    if re.match(r"^\d{4}-\d{1,2}-\d{1,2}", text):
        date = pd.to_datetime(text[:10], format="%Y-%m-%d", errors="coerce")
    else:
        date = pd.to_datetime(text, dayfirst=True, errors="coerce")

    if pd.isna(date):
        return None
    return date.strftime("%Y-%m-%d")


STANDARD_COLUMNS = [
    "external_id", "title", "company", "location_raw", "description", "salary_raw",
    "salary_min", "salary_max", "experience_raw", "category_raw", "extra_skills",
    "url", "posted_date", "source",
]


def clean_jobs(df, it_only=True):
    report = {"so_dong_ban_dau": len(df)}
    df = df.copy()

    for col in STANDARD_COLUMNS:
        if col not in df.columns:
            df[col] = None

    for col in ["title", "company", "location_raw", "salary_raw"]:
        df[col] = df[col].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    df["description"] = df["description"].astype("string").str.strip()

    before = len(df)
    df = df[df["title"].notna() & (df["title"].str.len() > 2)]
    report["bo_do_thieu_tieu_de"] = before - len(df)

    if it_only:
        before = len(df)
        keep = []
        for title, category in zip(df["title"], df["category_raw"]):
            keep.append(is_it_job(title, category))
        df = df.loc[keep]
        report["bo_do_khong_phai_cntt"] = before - len(df)

    before = len(df)
    df = df.drop_duplicates(subset=["external_id"])
    df["dup_key"] = df["title"].map(norm_key) + "|" + df["company"].map(norm_key)
    df = df.drop_duplicates(subset=["dup_key"])
    df = df.drop(columns=["dup_key"])
    report["bo_do_trung_lap"] = before - len(df)

    salary_min_list = []
    salary_max_list = []
    salary_raw_list = []
    found_in_description = 0
    for row in df.itertuples():
        low_value = None if is_missing(row.salary_min) else float(row.salary_min)
        high_value = None if is_missing(row.salary_max) else float(row.salary_max)
        raw = None if is_missing(row.salary_raw) else row.salary_raw

        if low_value is None and high_value is None and raw is not None:
            low_value, high_value = parse_salary(raw)
        
        if low_value is None and high_value is None and raw is None:
            sentence, low_value, high_value = extract_salary_from_text(row.description)
            if sentence is not None:
                raw = sentence
                found_in_description += 1
        
        low_value = check_salary(low_value)
        high_value = check_salary(high_value)
        if low_value is not None and high_value is not None and low_value > high_value:
            low_value, high_value = high_value, low_value

        salary_min_list.append(low_value)
        salary_max_list.append(high_value)
        salary_raw_list.append(raw)
    df["salary_min"] = salary_min_list
    df["salary_max"] = salary_max_list
    df["salary_raw"] = salary_raw_list
    report["luong_tim_thay_trong_mo_ta"] = found_in_description

    
    found_experience = 0
    experience_list = []
    for exp, desc in zip(df["experience_raw"], df["description"]):
        if is_missing(exp):
            exp = extract_experience(desc)
            if exp is not None:
                found_experience += 1
        experience_list.append(exp)
    df["experience_raw"] = experience_list
    report["kinh_nghiem_tim_thay_trong_mo_ta"] = found_experience

    
    level_list = []
    for title, exp in zip(df["title"], df["experience_raw"]):
        level_list.append(normalize_level(title, exp))
    df["level"] = level_list

    
    city_list = []
    for location, title in zip(df["location_raw"], df["title"]):
        city = normalize_city(location)
        if city == "Không rõ":
            city_from_title = normalize_city(title)
            if city_from_title != "Tỉnh khác":
                city = city_from_title
        city_list.append(city)
    df["city"] = city_list

    
    df["role"] = df["title"].map(classify_role)

    
    df["posted_date"] = df["posted_date"].map(parse_date)

    
    df["company"] = df["company"].fillna("Không rõ")
    df = df.astype(object).where(pd.notna(df), None)

    
    total = len(df)
    report["so_dong_sau_lam_sach"] = total
    if total > 0:
        has_salary = df["salary_min"].notna() | df["salary_max"].notna()
        report["ty_le_co_luong"] = round(has_salary.mean() * 100, 1)
        report["ty_le_khong_ro_thanh_pho"] = round((df["city"] == "Không rõ").mean() * 100, 1)
        report["ty_le_khong_ro_cap_bac"] = round((df["level"] == "Không rõ").mean() * 100, 1)
    else:
        report["ty_le_co_luong"] = 0.0
        report["ty_le_khong_ro_thanh_pho"] = 0.0
        report["ty_le_khong_ro_cap_bac"] = 0.0

    return df.reset_index(drop=True), report
