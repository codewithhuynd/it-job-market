import streamlit as st

from src.ui import get_connection, logout

st.set_page_config(page_title="Thị trường việc làm CNTT", page_icon="💼", layout="wide")
get_connection()  # tạo CSDL nếu chưa có

user = st.session_state.get("user")

if user is None:
    page = st.navigation([st.Page("views/login.py", title="Đăng nhập")])
else:
    pages = [
        st.Page("views/dashboard.py", title="Dashboard", default=True),
        st.Page("views/search.py", title="Tìm kiếm"),
        st.Page("views/skills.py", title="Kỹ năng"),
    ]
    if user["role"] == "admin":
        pages.append(st.Page("views/manage.py", title="Quản lý"))
        pages.append(st.Page("views/update_data.py", title="Cập nhật dữ liệu"))
    page = st.navigation(pages)

    with st.sidebar:
        st.write(f"Xin chào **{user['full_name'] or user['username']}** ({user['role']})")
        if st.button("Đăng xuất"):
            logout()
            st.rerun()

page.run()