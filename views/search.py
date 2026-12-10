import io

import streamlit as st

from src.config import LEVEL_ORDER
from src.ui import REMOTE_SOURCES, get_repo, require_login

require_login()
repo = get_repo()

st.title("Tìm kiếm tin tuyển dụng")

jobs = repo.jobs_dataframe()
all_sources = sorted(jobs["source"].dropna().unique())
cities = sorted(jobs["city"].dropna().unique())
roles = sorted(jobs["role"].dropna().unique())
levels = [lv for lv in LEVEL_ORDER if lv in set(jobs["level"].dropna())]
skills = repo.list_skills()["name"].tolist()

with st.form("search_form"):
    keyword = st.text_input("Từ khóa (tìm trong tiêu đề, công ty, mô tả)")
    col1, col2, col3 = st.columns(3)
    sel_cities = col1.multiselect("Thành phố", cities)
    sel_roles = col2.multiselect("Vị trí", roles)
    sel_levels = col3.multiselect("Cấp bậc", levels)
    col4, col5, col6 = st.columns(3)
    sel_skills = col4.multiselect("Kỹ năng (tin phải có đủ các kỹ năng đã chọn)", skills)
    market = col5.selectbox("Thị trường", ["Tất cả", "Việt Nam", "Remote quốc tế"])
    min_salary = col6.number_input("Lương tối thiểu (triệu VND/tháng)", min_value=0, value=0, step=5)
    only_with_salary = st.checkbox("Chỉ hiện tin có lương")
    st.form_submit_button("Tìm kiếm", type="primary")

if market == "Việt Nam":
    sources = [s for s in all_sources if s not in REMOTE_SOURCES]
elif market == "Remote quốc tế":
    sources = [s for s in all_sources if s in REMOTE_SOURCES]
else:
    sources = []

result = repo.search(
    keyword=keyword.strip(),
    cities=sel_cities,
    roles=sel_roles,
    levels=sel_levels,
    skills=sel_skills,
    min_salary=min_salary if min_salary > 0 else None,
    only_with_salary=only_with_salary,
    sources=sources,
)

table = result.drop(columns=["id"]).rename(columns={
    "title": "Vị trí tuyển", "company": "Công ty", "city": "Thành phố", "role": "Nhóm vị trí",
    "level": "Cấp bậc", "salary_min": "Lương từ", "salary_max": "Lương đến", "source": "Nguồn",
    "posted_date": "Ngày đăng", "url": "Link", "skills": "Kỹ năng",
})

if len(result) == 0:
    st.info("Không tìm thấy tin nào phù hợp. Hãy bớt điều kiện lọc.")
    st.stop()

note = " (chỉ hiện 5.000 tin đầu tiên)" if len(result) >= 5000 else ""
st.write(f"Tìm thấy **{len(result):,}** tin{note}".replace(",", "."))

st.dataframe(
    table,
    hide_index=True,
    width="stretch",
    column_config={
        "Link": st.column_config.LinkColumn("Link", display_text="Mở"),
        "Lương từ": st.column_config.NumberColumn("Lương từ (triệu)", format="%.1f"),
        "Lương đến": st.column_config.NumberColumn("Lương đến (triệu)", format="%.1f"),
    },
)

csv_bytes = table.to_csv(index=False).encode("utf-8-sig")
excel_buffer = io.BytesIO()
table.to_excel(excel_buffer, index=False, sheet_name="Ket qua")

col_a, col_b, _ = st.columns([1, 1, 4])
col_a.download_button("Tải CSV", csv_bytes, "ket_qua_tim_kiem.csv", "text/csv")
col_b.download_button(
    "Tải Excel", excel_buffer.getvalue(), "ket_qua_tim_kiem.xlsx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)