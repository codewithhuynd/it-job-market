import io

import streamlit as st

from src.config import LEVEL_ORDER
from src.ui import (REMOTE_SOURCES, card, current_market, fmt_int, fmt_salary, get_repo, market_phrase,
                    require_login, source_label)

require_login()
repo = get_repo()
market = current_market()

st.title("Tìm việc")

jobs = repo.jobs_dataframe()
all_sources = sorted(jobs["source"].dropna().unique())
cities = sorted(jobs["city"].dropna().unique())
roles = sorted(jobs["role"].dropna().unique())
levels = [lv for lv in LEVEL_ORDER if lv in set(jobs["level"].dropna())]
skills = repo.list_skills()["name"].tolist()

FILTER_KEYS = ["f_sources", "f_cities", "f_roles", "f_levels", "f_skills", "f_min_salary", "f_only_salary"]


def clear_filters():
    for key in FILTER_KEYS:
        st.session_state.pop(key, None)


def n_active_filters():
    n = 0
    for key in FILTER_KEYS:
        value = st.session_state.get(key)
        if value:                                   
            n += 1
    return n


if market == "Việt Nam":
    market_sources = [s for s in all_sources if s not in REMOTE_SOURCES]
elif market == "Remote quốc tế":
    market_sources = [s for s in all_sources if s in REMOTE_SOURCES]
else:
    market_sources = all_sources
source_counts = jobs["source"].value_counts()
market_sources = sorted(market_sources, key=lambda s: -source_counts.get(s, 0))   

if "f_sources" in st.session_state:
    st.session_state["f_sources"] = [s for s in st.session_state["f_sources"] if s in market_sources]

search_box = card("search")
search_col, filter_col = search_box.columns([5, 1], vertical_alignment="bottom")
keyword = search_col.text_input("Từ khóa", placeholder="Tìm theo vị trí, công ty hoặc nội dung tin, ví dụ: python, data",
                                label_visibility="collapsed", icon=":material/search:")
n_filters = n_active_filters()
with filter_col.popover(f"Bộ lọc ({n_filters})" if n_filters else "Bộ lọc", icon=":material/tune:",
                        width="stretch"):
    sel_sources = st.multiselect("Nguồn dữ liệu", market_sources, key="f_sources",
                                 format_func=lambda s: f"{source_label(s)} ({fmt_int(source_counts.get(s, 0))})",
                                 help="Để trống = mọi nguồn của thị trường đang chọn ở thanh bên")
    sel_cities = st.multiselect("Thành phố", cities, key="f_cities")
    sel_roles = st.multiselect("Nhóm vị trí", roles, key="f_roles")
    sel_levels = st.multiselect("Cấp bậc", levels, key="f_levels")
    sel_skills = st.multiselect("Kỹ năng", skills, key="f_skills",
                                help="Tin phải có đủ tất cả kỹ năng đã chọn")
    min_salary = st.number_input("Lương tối thiểu (triệu VND/tháng)", min_value=0, step=5, key="f_min_salary")
    only_with_salary = st.checkbox("Chỉ hiện tin có ghi lương", key="f_only_salary")
    st.button("Xóa bộ lọc", on_click=clear_filters, icon=":material/close:", type="tertiary")

result = repo.search(
    keyword=keyword.strip(),
    cities=sel_cities,
    roles=sel_roles,
    levels=sel_levels,
    skills=sel_skills,
    min_salary=min_salary if min_salary > 0 else None,
    only_with_salary=only_with_salary,
    sources=sel_sources or (market_sources if market != "Tất cả" else []),
)

if len(result) == 0:
    st.info("Không tìm thấy tin nào phù hợp. Thử bớt điều kiện lọc hoặc đổi thị trường ở thanh bên.")
    st.stop()


export = result.drop(columns=["id"]).assign(source=result["source"].map(source_label)).rename(columns={
    "title": "Vị trí tuyển", "company": "Công ty", "city": "Thành phố", "role": "Nhóm vị trí",
    "level": "Cấp bậc", "salary_min": "Lương từ (triệu)", "salary_max": "Lương đến (triệu)", "source": "Nguồn",
    "posted_date": "Ngày đăng", "url": "Link", "skills": "Kỹ năng",
})


def excel_bytes():
    buffer = io.BytesIO()
    export.to_excel(buffer, index=False, sheet_name="Ket qua")
    return buffer.getvalue()


results = card("results")
count_col, csv_col, xlsx_col = results.columns([4, 1, 1], vertical_alignment="center")
if len(result) >= 5000:
    count_col.markdown("Đang hiện **5.000** tin mới nhất. Nhập từ khóa hoặc dùng bộ lọc để thu hẹp.")
else:
    count_col.markdown(f"Tìm thấy **{fmt_int(len(result))}** tin {market_phrase(market)}")
csv_col.download_button("CSV", export.to_csv(index=False).encode("utf-8-sig"), "ket_qua_tim_kiem.csv",
                        "text/csv", icon=":material/download:", width="stretch")
xlsx_col.download_button("Excel", excel_bytes, "ket_qua_tim_kiem.xlsx",
                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         icon=":material/download:", width="stretch")

table = result.assign(
    salary=[fmt_salary(lo, hi) for lo, hi in zip(result["salary_min"], result["salary_max"])],
    skill_list=result["skills"].fillna("").map(lambda s: [x for x in s.split(", ") if x]),
    source_name=result["source"].map(source_label),
)[["title", "company", "city", "level", "salary", "skill_list", "source_name", "posted_date", "url"]]

results.dataframe(
    table,
    hide_index=True,
    width="stretch",
    height=600,
    row_height=42,
    column_config={
        "title": st.column_config.TextColumn("Vị trí tuyển", width=260),
        "company": st.column_config.TextColumn("Công ty", width=150),
        "city": "Nơi làm",
        "level": "Cấp bậc",
        "salary": st.column_config.TextColumn("Lương", width=125),
        "skill_list": st.column_config.ListColumn("Kỹ năng", width="medium"),
        "source_name": "Nguồn",
        "posted_date": "Ngày đăng",
        "url": st.column_config.LinkColumn("Tin gốc", display_text="Mở", width="small"),
    },
)
