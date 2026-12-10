import streamlit as st

from src.ui import require_login

require_login()
st.title("Cập nhật dữ liệu")
