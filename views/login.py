import streamlit as st

from src.auth import check_login
from src.ui import get_connection

st.title("Đăng nhập")
st.caption("Hệ thống phân tích thị trường việc làm CNTT")

with st.form("login_form"):
    username = st.text_input("Tên đăng nhập")
    password = st.text_input("Mật khẩu", type="password")
    submitted = st.form_submit_button("Đăng nhập", type="primary")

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