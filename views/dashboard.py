import plotly.express as px
import streamlit as st

from src.analysis import stats
from src.config import LEVEL_ORDER
from src.report import render_report
from src.ui import get_repo, require_login

require_login()
repo = get_repo()

st.title("Dashboard thị trường việc làm CNTT")

market = st.radio("Thị trường", ["Việt Nam", "Remote quốc tế", "Tất cả"], horizontal=True)
all_jobs = repo.jobs_dataframe()
jobs = stats.filter_market(all_jobs, market)

if len(jobs) == 0:
    st.info("Chưa có tin nào cho thị trường này.")
    st.stop()

ov = stats.overview(jobs)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Số tin", f"{ov['n_jobs']:,}".replace(",", "."))
c2.metric("Số công ty", f"{ov['n_companies']:,}".replace(",", "."))
c3.metric("Lương trung vị", "–" if ov["median_salary"] is None else f"{ov['median_salary']:.1f} triệu")
c4.metric("Tin có lương", f"{ov['pct_with_salary']}%")


def bar_chart(data, column, title, order=None):
    fig = px.bar(data, x="so_tin", y=column, orientation="h", title=title, text="so_tin",
                 labels={"so_tin": "Số tin", column: ""},
                 category_orders={column: order or data[column].tolist()})
    fig.update_layout(height=400, margin=dict(l=0, r=0, t=40, b=0))
    return fig


col_a, col_b = st.columns(2)
col_a.plotly_chart(bar_chart(stats.count_by(jobs, "role", top=15), "role", "Số tin theo vị trí"),
                   width="stretch")
col_b.plotly_chart(bar_chart(stats.count_by(jobs, "city"), "city", "Số tin theo thành phố"),
                   width="stretch")

levels = stats.count_by(jobs, "level", top=20)
col_c, col_d = st.columns(2)
col_c.plotly_chart(bar_chart(levels, "level", "Số tin theo cấp bậc", order=LEVEL_ORDER), width="stretch")

salary = stats.add_salary_mid(jobs).dropna(subset=["salary_mid"])
fig = px.box(salary, x="level", y="salary_mid", title="Lương theo cấp bậc (triệu VND/tháng)",
             category_orders={"level": LEVEL_ORDER},
             labels={"level": "Cấp bậc", "salary_mid": "Lương (triệu VND/tháng)"})
fig.update_layout(height=400, margin=dict(l=0, r=0, t=40, b=0))
col_d.plotly_chart(fig, width="stretch")
col_d.caption(f"Chỉ {ov['pct_with_salary']}% tin có ghi lương ({len(salary):,} tin), "
              "nên biểu đồ lương chỉ phản ánh nhóm tin này.".replace(",", "."))

with st.expander("Số tin theo tháng đăng"):
    months = stats.jobs_by_month(jobs)
    if len(months) == 0:
        st.write("Các tin của thị trường này không có ngày đăng.")
    else:
        st.plotly_chart(px.bar(months, x="thang", y="so_tin", labels={"thang": "Tháng", "so_tin": "Số tin"}),
                        width="stretch")
        st.caption(f"Chỉ tính {months['so_tin'].sum()} tin có ngày đăng (Jobicy, Remotive, CareerViet).")

st.divider()
html = render_report(all_jobs, repo.job_skills_dataframe(), market=market)
st.download_button("Tải báo cáo HTML", html.encode("utf-8"), "bao_cao_thi_truong_it.html", "text/html",
                   type="primary")