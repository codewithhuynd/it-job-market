import os
import threading

import plotly.graph_objects as go
import streamlit as st

from src.auth import ensure_default_users
from src.config import DB_PATH, RAW_DIR
from src.db.connection import get_conn, init_db
from src.db.repository import JobRepository

REMOTE_SOURCES = ("jobicy", "remotive")


_build_lock = threading.Lock()


def raw_data_files():
    files = list(RAW_DIR.glob("*.csv"))
    files += list((RAW_DIR / "api").glob("*.json"))
    files += list((RAW_DIR / "scrape").glob("*.json"))
    return files


def raw_data_is_newer():
    db_time = DB_PATH.stat().st_mtime
    return any(f.stat().st_mtime > db_time for f in raw_data_files())


def sync_database():
    if DB_PATH.exists() and not raw_data_is_newer():
        return
    with _build_lock:
        first_time = not DB_PATH.exists()
        if not first_time and not raw_data_is_newer():
            return                                   
        from src.pipeline import build_database
        message = "Đang tạo cơ sở dữ liệu lần đầu" if first_time else "Đang nạp dữ liệu mới"
        with st.spinner(message + ", vui lòng chờ..."):
            build_database(verbose=False)
        os.utime(DB_PATH)                          


@st.cache_resource
def _open_connection():
    conn = get_conn()
    init_db(conn)
    ensure_default_users(conn)
    return conn


def get_connection():
    # Kiểm tra ngoài cache_resource để mỗi lần dữ liệu mới được push lên đều được phát hiện.
    sync_database()
    return _open_connection()


def get_repo():
    return JobRepository(get_connection())


def require_login(admin=False):
    user = st.session_state.get("user")
    if user is None:
        st.warning("Vui lòng đăng nhập")
        st.stop()
    if admin and user["role"] != "admin":
        st.error("Trang này chỉ dành cho admin")
        st.stop()
    return user


def logout():
    st.session_state.pop("user", None)



MARKETS = ["Việt Nam", "Remote quốc tế", "Tất cả"]
NEUTRAL = "#A3AAB4"
TEXT = "#1E2530"
MUTED = "#5B6573"


ACCENTS = {
    "blue": "#3D5A80",     
    "green": "#4A7C74",    
    "violet": "#7A6A9A",   
    "orange": "#B4883C",   
    "red": "#A65A4A",      
}


SKILL_COLORS = {
    "Ngôn ngữ": "#3D5A80",
    "Framework": "#7A6A9A",
    "Cloud/DevOps": "#5B93A3",
    "Dữ liệu/AI": "#A8708C",
    "CSDL": "#B4883C",
    "Kiểm thử": "#6A9364",
    "Công cụ": "#8C939D",
    "Ngoại ngữ": "#A65A4A",
}


def skill_color(category):
    return SKILL_COLORS.get(category, NEUTRAL)


def tint(hex_color, amount):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    mix = [round(c + (255 - c) * amount) for c in (r, g, b)]
    return "#{:02X}{:02X}{:02X}".format(*mix)



SOURCE_LABELS = {
    "it_job_posting": "IT-Job-Posting",
    "jobscraper_itviec": "ITviec (job-scraper)",
    "jobscraper_topcv": "TopCV (job-scraper)",
    "jobscraper_careerviet": "CareerViet (job-scraper)",
    "vietjobs": "VietJobs – TopCV 2025",
    "jobicy": "Jobicy",
    "remotive": "Remotive",
    "scrape_itviec": "ITviec",
    "scrape_topdev": "TopDev",
    "upload": "Tải lên",
    "manual": "Nhập tay",
}


def source_label(code):
    return SOURCE_LABELS.get(code, code)


def fmt_int(n):
    return f"{int(n):,}".replace(",", ".")


def fmt_num(x, decimals=1):
    return f"{x:,.{decimals}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def fmt_salary(low, high):
    has_low = low is not None and low == low          
    has_high = high is not None and high == high
    if has_low and has_high:
        if low == high:
            return f"{fmt_num(low, 0)} triệu"
        return f"{fmt_num(low, 0)}–{fmt_num(high, 0)} triệu"
    if has_low:
        return f"Từ {fmt_num(low, 0)} triệu"
    if has_high:
        return f"Đến {fmt_num(high, 0)} triệu"
    return "–"


def market_phrase(market):
    return {"Việt Nam": "tại Việt Nam", "Remote quốc tế": "remote quốc tế",
            "Tất cả": "của cả hai thị trường"}[market]




def current_market():
    return st.session_state.get("market", "Việt Nam")


def market_picker():
    st.session_state["_market_widget"] = current_market()

    def sync():
        st.session_state["market"] = st.session_state["_market_widget"]

    st.sidebar.radio("Thị trường", MARKETS, key="_market_widget", on_change=sync,
                     help="Remote quốc tế: tin làm từ xa cho công ty nước ngoài (Jobicy, Remotive)")




def apply_styles():
    css = f"""
    [class*="st-key-card_"] {{ background: #FFFFFF; padding: 1.1rem 1.4rem 1rem; }}
    [class*="st-key-card_"] [data-testid="stHeadingWithActionElements"] h3,
    [class*="st-key-card_"] h3 {{ padding-bottom: 0.6rem; border-bottom: 1px solid #E3E6EA; margin-bottom: 0.4rem; }}
    [data-testid="stForm"] {{ background: #FFFFFF; }}
    .st-key-kpis {{ background: #FFFFFF; border: 1px solid #D3D8DF; border-radius: 0.2rem; padding: 1rem 0; }}
    .st-key-kpis [data-testid="stColumn"] + [data-testid="stColumn"] {{ border-left: 1px solid #E3E6EA; }}
    .st-key-kpis [data-testid="stMetric"] {{ padding: 0 1.4rem; }}
    .st-key-kpis [data-testid="stMetricLabel"] p {{ color: {MUTED}; }}
    """
    st.html(f"<style>{css}</style>")


def card(name, color=None):
    return st.container(border=True, key=f"card_{name}")


def section_title(text, icon=None, color=None):
    st.subheader(text, anchor=False)


def kpi_row(items):
    with st.container(key="kpis"):
        for col, (label, value, help) in zip(st.columns(len(items), gap=None), items):
            col.metric(label, value, help=help)


def color_legend(items):
    chips = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:0.4rem;margin:0 1.2rem 0.3rem 0;">'
        f'<span style="width:0.8rem;height:0.8rem;background:{color};"></span>{name}</span>'
        for name, color in items.items())
    st.markdown(f'<div style="font-size:0.9rem;line-height:1.6;color:{MUTED};">{chips}</div>',
                unsafe_allow_html=True)




CHART_CONFIG = {"displayModeBar": False}


def style_chart(fig, height=360):
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=16, t=8, b=0),
        separators=",.",                            
        showlegend=False,
        xaxis_title=None,
        yaxis_title=None,
        font=dict(color=TEXT, size=16),
        bargap=0.3,
        hoverlabel=dict(bgcolor="white"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def hbar(data, label, value="so_tin", color=ACCENTS["blue"], colors=None, unit="tin", percent=False,
         salary=False, height=None):
    labels = data[label].astype(str).tolist()
    values = data[value].tolist()
    if colors is None:
        colors = color
    if percent:
        texts = [fmt_num(v) + "%" for v in values]
        hover = "%{y}: %{x:.1f}% số tin<extra></extra>"
    elif salary:
        texts = [fmt_num(v) + " triệu" for v in values]
        hover = "%{y}: %{x:.1f} triệu/tháng<extra></extra>"
    else:
        texts = [fmt_int(v) for v in values]
        hover = "%{y}: %{x:,} " + unit + "<extra></extra>"

    fig = go.Figure(go.Bar(x=values, y=labels, orientation="h", marker_color=colors, text=texts,
                           textposition="outside", cliponaxis=False, hovertemplate=hover,
                           textfont=dict(size=16, color=TEXT)))
    fig.update_traces(marker_line_width=0)
    fig.update_yaxes(autorange="reversed", showgrid=False)     
    fig.update_xaxes(visible=False)
    style_chart(fig, height or max(200, 40 * len(labels) + 30))        
    fig.update_layout(margin=dict(r=90 if salary else 56))                        
    return fig


def show_chart(fig):
    st.plotly_chart(fig, width="stretch", config=CHART_CONFIG)
