import plotly.express as px
import streamlit as st

from src.analysis import stats
from src.ui import get_repo, require_login

require_login()
repo = get_repo()

st.title("Kỹ năng được yêu cầu")

market = st.radio("Thị trường", ["Việt Nam", "Remote quốc tế", "Tất cả"], horizontal=True)
jobs = stats.filter_market(repo.jobs_dataframe(), market)
all_skills = repo.job_skills_dataframe()
skills = all_skills[all_skills["job_id"].isin(jobs["id"])]   

if len(skills) == 0:
    st.info("Chưa có dữ liệu kỹ năng cho thị trường này.")
    st.stop()

top = stats.top_skills(skills, n_jobs=len(jobs), n=20)
fig = px.bar(top, x="phan_tram", y="skill", orientation="h", text="phan_tram",
             title=f"Top 20 kỹ năng (% trên {len(jobs):,} tin)".replace(",", "."),
             labels={"phan_tram": "% số tin", "skill": ""},
             category_orders={"skill": top["skill"].tolist()}, hover_data={"so_tin": True})
fig.update_traces(texttemplate="%{text}%")
fig.update_layout(height=600, margin=dict(l=0, r=0, t=40, b=0))
st.plotly_chart(fig, width="stretch")

st.subheader("Kỹ năng theo vị trí")
by_role = stats.skills_by_role(jobs, skills, n=10)
roles = stats.count_by(jobs, "role", top=50)["role"].tolist()      
roles = [r for r in roles if r in set(by_role["role"])]
role = st.selectbox("Chọn vị trí", roles)
data = by_role[by_role["role"] == role]
n_role = (jobs["role"] == role).sum()
fig = px.bar(data, x="so_tin", y="skill", orientation="h", text="so_tin",
             title=f"Top 10 kỹ năng của {role} ({n_role} tin)",
             labels={"so_tin": "Số tin", "skill": ""}, category_orders={"skill": data["skill"].tolist()})
fig.update_layout(height=400, margin=dict(l=0, r=0, t=40, b=0))
st.plotly_chart(fig, width="stretch")

st.subheader("Lương trung vị theo kỹ năng")
salary = stats.salary_by_skill(jobs, skills, min_count=10)
if len(salary) == 0:
    st.write("Chưa đủ tin có lương để thống kê (mỗi kỹ năng cần ít nhất 10 tin có lương).")
else:
    st.dataframe(
        salary.rename(columns={"skill": "Kỹ năng", "luong_trung_vi": "Lương trung vị (triệu VND/tháng)",
                               "so_tin": "Số tin có lương"}),
        hide_index=True, width="stretch",
        column_config={"Lương trung vị (triệu VND/tháng)": st.column_config.NumberColumn(format="%.1f")},
    )
    st.caption("Chỉ tính kỹ năng có ít nhất 10 tin ghi lương.")