import streamlit as st

from src.analysis import stats
from src.ui import (SKILL_COLORS, card, color_legend, current_market, fmt_int, fmt_num, get_repo, hbar,
                    market_phrase, require_login, section_title, show_chart, skill_color)

require_login()
repo = get_repo()

market = current_market()
jobs = stats.filter_market(repo.jobs_dataframe(), market)
all_skills = repo.job_skills_dataframe()
skills = all_skills[all_skills["job_id"].isin(jobs["id"])]

if len(skills) == 0:
    st.info("Chưa có dữ liệu kỹ năng cho thị trường này. Chọn thị trường khác ở thanh bên.")
    st.stop()


categories = all_skills.drop_duplicates("skill").set_index("skill")["category"]


def colors_for(skill_names):
    return [skill_color(categories.get(name)) for name in skill_names]


top = stats.top_skills(skills, n_jobs=len(jobs), n=20)
first = top.iloc[0]
st.title(f"{first['skill']} có mặt trong {fmt_num(first['phan_tram'])}% tin IT {market_phrase(market)}, "
         f"nhiều nhất trong {fmt_int(len(jobs))} tin.")
color_legend(SKILL_COLORS)

with card("top"):
    section_title("Top 20 kỹ năng")
    st.caption("Tỷ lệ phần trăm số tin có nhắc tới kỹ năng. Một tin có thể yêu cầu nhiều kỹ năng.")
    show_chart(hbar(top, "skill", value="phan_tram", colors=colors_for(top["skill"]), percent=True))

left, right = st.columns(2, gap="medium")

with left, card("by_role"):
    section_title("Kỹ năng theo vị trí")
    by_role = stats.skills_by_role(jobs, skills, n=10)
    roles = stats.count_by(jobs, "role", top=50)["role"].tolist()
    roles = [r for r in roles if r in set(by_role["role"])]
    role = st.selectbox("Chọn nhóm vị trí", roles)
    data = by_role[by_role["role"] == role]
    n_role = int((jobs["role"] == role).sum())
    st.caption(f"Top 10 kỹ năng trong {fmt_int(n_role)} tin {role}")
    show_chart(hbar(data, "skill", colors=colors_for(data["skill"])))

with right, card("salary"):
    section_title("Lương trung vị theo kỹ năng")
    salary = stats.salary_by_skill(jobs, skills, min_count=10)
    if len(salary) == 0:
        st.write("Chưa đủ tin có ghi lương để thống kê (mỗi kỹ năng cần ít nhất 10 tin có lương).")
    else:
        st.caption("15 kỹ năng có lương trung vị cao nhất, triệu VND/tháng. "
                   "Chỉ tính kỹ năng có ít nhất 10 tin ghi lương.")
        head = salary.head(15)
        show_chart(hbar(head, "skill", value="luong_trung_vi", colors=colors_for(head["skill"]), salary=True))
        with st.expander(f"Xem bảng đầy đủ ({len(salary)} kỹ năng)"):
            st.dataframe(
                salary.assign(nhom=salary["skill"].map(categories)),
                hide_index=True,
                width="stretch",
                row_height=40,
                column_order=["skill", "nhom", "luong_trung_vi", "so_tin"],
                column_config={
                    "skill": "Kỹ năng",
                    "nhom": "Nhóm",
                    "luong_trung_vi": st.column_config.NumberColumn("Lương trung vị (triệu)", format="%.1f"),
                    "so_tin": st.column_config.NumberColumn("Số tin có lương", format="%d"),
                },
            )
