from datetime import datetime

import streamlit as st

from src.ui import apply_styles, fmt_int, get_connection, get_repo, logout, market_picker

st.set_page_config(page_title="Thị trường việc làm CNTT", page_icon="assets/logo_mark.svg", layout="wide")
get_connection()  
st.logo("assets/logo.svg", icon_image="assets/logo_mark.svg", size="large")
apply_styles()

user = st.session_state.get("user")

if user is None:
    page = st.navigation([st.Page("views/login.py", title="Đăng nhập", icon=":material/login:")],
                         position="hidden")
else:
    pages = {
        "Khám phá": [
            st.Page("views/dashboard.py", title="Tổng quan", icon=":material/insights:", default=True),
            st.Page("views/search.py", title="Tìm việc", icon=":material/search:"),
            st.Page("views/skills.py", title="Kỹ năng", icon=":material/psychology:"),
        ],
    }
    if user["role"] == "admin":
        pages["Quản trị"] = [
            st.Page("views/manage.py", title="Quản lý dữ liệu", icon=":material/edit_note:"),
            st.Page("views/update_data.py", title="Cập nhật dữ liệu", icon=":material/sync:"),
        ]
    page = st.navigation(pages)

   
    if page.title in ("Tổng quan", "Tìm việc", "Kỹ năng"):
        market_picker()

    with st.sidebar:
        st.divider()
        counts = get_repo().counts()
        if counts["last_run"]:
            updated = datetime.fromisoformat(counts["last_run"]).strftime("%d/%m/%Y %H:%M")
            st.caption(f"{fmt_int(counts['jobs'])} tin, cập nhật lần cuối {updated}")
        name = user["full_name"] or user["username"]
        role = "Quản trị viên" if user["role"] == "admin" else "Người dùng"
        st.markdown(f"**{name}**  \n{role}")
        if st.button("Đăng xuất", icon=":material/logout:", type="tertiary"):
            logout()
            st.rerun()

page.run()
