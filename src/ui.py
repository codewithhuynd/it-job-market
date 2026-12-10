import streamlit as st

from src.auth import ensure_default_users
from src.config import DB_PATH
from src.db.connection import get_conn, init_db
from src.db.repository import JobRepository

REMOTE_SOURCES = ("jobicy", "remotive")


@st.cache_resource
def get_connection():
    if not DB_PATH.exists():
        from src.pipeline import build_database
        with st.spinner("Đang tạo cơ sở dữ liệu lần đầu, vui lòng chờ..."):
            build_database(verbose=False)
    conn = get_conn()
    init_db(conn)
    ensure_default_users(conn)
    return conn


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