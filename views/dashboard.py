import plotly.express as px
import streamlit as st

from src.analysis import stats
from src.config import LEVEL_ORDER
from src.report import render_report
from src.ui import (ACCENTS, CHART_CONFIG, NEUTRAL, SKILL_COLORS, card, color_legend, current_market, fmt_int,
                    fmt_num, get_repo, hbar, kpi_row, market_phrase, require_login, section_title, show_chart,
                    skill_color, style_chart, tint)

require_login()
repo = get_repo()

market = current_market()
all_jobs = repo.jobs_dataframe()
all_skills = repo.job_skills_dataframe()
jobs = stats.filter_market(all_jobs, market)

if len(jobs) == 0:
    st.info("Chưa có tin nào cho thị trường này. Chọn thị trường khác ở thanh bên.")
    st.stop()

ov = stats.overview(jobs)
roles = stats.count_by(jobs, "role", top=15)


named_roles = roles[~roles["role"].isin(["Khác", "Software (chung)", "Không rõ"])]
head, action = st.columns([4, 1], vertical_alignment="bottom")
if len(named_roles) > 0:
    top_role = named_roles.iloc[0]
    pct = top_role["so_tin"] / ov["n_jobs"] * 100
    head.title(f"{top_role['role']} là nhóm vị trí tuyển nhiều nhất, chiếm {fmt_num(pct)}% "
               f"trong {fmt_int(ov['n_jobs'])} tin IT {market_phrase(market)}.")
else:
    head.title(f"{fmt_int(ov['n_jobs'])} tin IT {market_phrase(market)}")


def report_bytes():
    return render_report(all_jobs, all_skills, market=market).encode("utf-8")


action.download_button("Tải báo cáo", report_bytes, "bao_cao_thi_truong_it.html", "text/html",
                       icon=":material/download:", width="stretch", type="primary")


kpi_row([
    ("Tin tuyển dụng", fmt_int(ov["n_jobs"]), None),
    ("Công ty", fmt_int(ov["n_companies"]), None),
    ("Lương trung vị", "–" if ov["median_salary"] is None else f"{fmt_num(ov['median_salary'])} tr",
     "Triệu VND/tháng, chỉ tính tin có ghi lương."),
    ("Tin có ghi lương", f"{fmt_num(ov['pct_with_salary'])}%", None),
])

left, right = st.columns([2, 1], gap="medium")
with left, card("roles"):
    section_title("Vị trí tuyển nhiều nhất")
    show_chart(hbar(roles, "role", color=ACCENTS["blue"]))
with right, card("cities"):
    section_title("Thành phố")
    show_chart(hbar(stats.count_by(jobs, "city"), "city", color=ACCENTS["green"]))


ranked = [lv for lv in LEVEL_ORDER if lv != "Không rõ"]
level_colors = {lv: tint(ACCENTS["violet"], 0.55 * (1 - i / (len(ranked) - 1))) for i, lv in enumerate(ranked)}
level_colors["Không rõ"] = NEUTRAL

left, right = st.columns(2, gap="medium")
with left, card("levels"):
    section_title("Cấp bậc")
    levels = stats.count_by(jobs, "level", top=20)
    levels["order"] = levels["level"].map({lv: i for i, lv in enumerate(LEVEL_ORDER)})
    levels = levels.sort_values("order")
    show_chart(hbar(levels, "level", colors=[level_colors.get(lv, NEUTRAL) for lv in levels["level"]]))
with right, card("salary"):
    section_title("Lương theo cấp bậc")
    salary = stats.add_salary_mid(jobs).dropna(subset=["salary_mid"])
    present = [lv for lv in LEVEL_ORDER if lv in set(salary["level"])]
    fig = px.box(salary, x="level", y="salary_mid", color="level", category_orders={"level": present},
                 color_discrete_map=level_colors,
                 labels={"level": "Cấp bậc", "salary_mid": "Lương (triệu VND/tháng)"})
    fig.update_traces(hovertemplate="%{x}: %{y:.1f} triệu<extra></extra>")
    style_chart(fig, height=380)
    fig.update_yaxes(title_text="triệu VND/tháng", gridcolor="#E3E6EA")
    show_chart(fig)
    st.caption(f"Tính trên {fmt_int(len(salary))} tin có ghi lương ({fmt_num(ov['pct_with_salary'])}% số tin), "
               "nên chỉ phản ánh nhóm tin này. Mỗi tin lấy mức giữa của khoảng lương; "
               "lương trung vị ở trên là trung vị của các mức này.")

skills = all_skills[all_skills["job_id"].isin(jobs["id"])]
top10 = stats.top_skills(skills, n_jobs=len(jobs), n=10)
categories = skills.drop_duplicates("skill").set_index("skill")["category"]
with card("skills"):
    section_title("Kỹ năng được yêu cầu nhiều nhất")
    if len(top10) > 0:
        shown = {c: SKILL_COLORS[c] for c in dict.fromkeys(categories.reindex(top10["skill"])) if c in SKILL_COLORS}
        color_legend(shown)
        show_chart(hbar(top10, "skill", value="phan_tram", percent=True,
                        colors=[skill_color(categories.get(s)) for s in top10["skill"]]))
        st.caption("Tỷ lệ phần trăm số tin có nhắc tới kỹ năng. Màu theo nhóm kỹ năng.")
    st.page_link("views/skills.py", label="Xem phân tích kỹ năng đầy đủ", icon=":material/arrow_forward:")

with st.expander("Số tin theo tháng đăng"):
    months = stats.jobs_by_month(jobs)
    if len(months) == 0:
        st.write("Các tin của thị trường này không có ngày đăng.")
    else:
        fig = px.bar(months, x="thang", y="so_tin", color_discrete_sequence=[ACCENTS["blue"]])
        fig.update_traces(hovertemplate="%{x}: %{y:,} tin<extra></extra>")
        st.plotly_chart(style_chart(fig, height=300), width="stretch", config=CHART_CONFIG)
        st.caption(f"Chỉ tính {fmt_int(months['so_tin'].sum())} tin có ngày đăng.")
