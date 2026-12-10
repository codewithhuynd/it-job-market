from datetime import datetime

from jinja2 import Environment, FileSystemLoader, select_autoescape

from src.analysis import stats
from src.config import LEVEL_ORDER, TEMPLATE_DIR


def render_report(jobs_df, skills_df, market="Việt Nam"):
    jobs = stats.filter_market(jobs_df, market)
    skills = skills_df[skills_df["job_id"].isin(jobs["id"])]

    salary_levels = stats.salary_by(jobs, "level", min_count=5)
    salary_levels["thu_tu"] = salary_levels["level"].map({lv: i for i, lv in enumerate(LEVEL_ORDER)})
    salary_levels = salary_levels.sort_values("thu_tu")

    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape(["html"]))
    template = env.get_template("report.html")
    return template.render(
        market=market,
        created=datetime.now().strftime("%d/%m/%Y %H:%M"),
        overview=stats.overview(jobs),
        roles=stats.count_by(jobs, "role").to_dict("records"),
        cities=stats.count_by(jobs, "city").to_dict("records"),
        top_skills=stats.top_skills(skills, n_jobs=len(jobs), n=20).to_dict("records"),
        salary_levels=salary_levels.to_dict("records"),
        salary_skills=stats.salary_by_skill(jobs, skills, min_count=10).head(15).to_dict("records"),
    )