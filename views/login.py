import streamlit as st

from src.auth import check_login
from src.ui import fmt_int, get_connection, get_repo

_, center, _ = st.columns([1, 1.1, 1])

with center:
    st.space("large")
    st.image("assets/logo.svg", width=220)
    st.title("Đăng nhập")
    n_jobs = get_repo().counts()["jobs"]
    st.write(f"Xem thống kê vị trí, kỹ năng và mức lương từ {fmt_int(n_jobs)} tin tuyển dụng IT.")

    with st.form("login_form"):
        username = st.text_input("Tên đăng nhập")
        password = st.text_input("Mật khẩu", type="password")
        submitted = st.form_submit_button("Đăng nhập", type="primary", width="stretch")

    if submitted:
        if username.strip() == "" or password == "":
            st.warning("Vui lòng nhập đủ tên đăng nhập và mật khẩu")
        else:
            user = check_login(get_connection(), username, password)
            if user is None:
                st.error("Sai tên đăng nhập hoặc mật khẩu")
            else:
                st.session_state["user"] = user
                st.rerun()
