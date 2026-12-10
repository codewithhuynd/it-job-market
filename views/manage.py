import sqlite3

import streamlit as st

from src.auth import create_user, delete_user, list_users
from src.config import LEVEL_ORDER, MAIN_CITIES
from src.db.repository import Job
from src.ui import get_connection, get_repo, require_login

user = require_login(admin=True)
repo = get_repo()
conn = get_connection()

st.title("Quản lý")

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))


def done(message):
    st.session_state["flash"] = message
    st.session_state["form_ver"] = st.session_state.get("form_ver", 0) + 1
    st.rerun()


ver = st.session_state.get("form_ver", 0)


def job_fields(job, roles, skill_names):
    """Các ô nhập của một tin. job là dict từ repo.get (sửa) hoặc {} (thêm mới). Trả về Job."""
    def pick(options, value):
        return options.index(value) if value in options else 0

    title = st.text_input("Vị trí tuyển *", job.get("title", ""))
    col1, col2 = st.columns(2)
    company = col1.text_input("Công ty", job.get("company") or "")
    city = col2.selectbox("Thành phố", MAIN_CITIES, index=pick(MAIN_CITIES, job.get("city")))
    col3, col4 = st.columns(2)
    role = col3.selectbox("Nhóm vị trí", roles, index=pick(roles, job.get("role")))
    level = col4.selectbox("Cấp bậc", LEVEL_ORDER, index=pick(LEVEL_ORDER, job.get("level") or "Không rõ"))
    col5, col6 = st.columns(2)
    salary_min = col5.number_input("Lương từ (triệu VND/tháng)", min_value=0.0, step=1.0,
                                   value=job.get("salary_min"))
    salary_max = col6.number_input("Lương đến (triệu VND/tháng)", min_value=0.0, step=1.0,
                                   value=job.get("salary_max"))
    skills = st.multiselect("Kỹ năng (để trống thì tự tách từ mô tả)", skill_names,
                            default=[s for s in job.get("skills", []) if s in skill_names])
    url = st.text_input("Link tin gốc", job.get("url") or "")
    description = st.text_area("Mô tả", job.get("description") or "", height=150)
    return Job(title=title, company=company or None, city=city, role=role, level=level,
               salary_min=salary_min, salary_max=salary_max, description=description or None,
               url=url or None, skills=skills)


tab_jobs, tab_skills, tab_users = st.tabs(["Tin tuyển dụng", "Kỹ năng", "Tài khoản"])

# ---------------- Tab 1: Tin tuyển dụng ----------------
with tab_jobs:
    roles = sorted(repo.jobs_dataframe()["role"].dropna().unique()) or ["Khác"]
    skill_names = repo.list_skills()["name"].tolist()

    st.subheader("Sửa hoặc xóa tin")
    keyword = st.text_input("Tìm tin cần sửa theo từ khóa", key="manage_keyword")
    found = repo.search(keyword=keyword.strip(), limit=200)
    st.caption(f"Hiện {len(found)} tin mới nhất khớp từ khóa (tối đa 200).")

    if len(found) > 0:
        labels = {row.id: f"#{row.id} – {row.title} – {row.company or 'Không rõ công ty'}"
                  for row in found.itertuples()}
        job_id = st.selectbox("Chọn tin", list(labels), format_func=labels.get)
        job = repo.get(job_id)

        with st.form(f"edit_job_{job_id}"):
            edited = job_fields(job, roles, skill_names)
            if st.form_submit_button("Lưu thay đổi", type="primary"):
                if len(edited.skills) == 0:     
                    edited.skills = job["skills"]
                try:
                    repo.update(job_id, edited)
                    done(f"Đã cập nhật tin #{job_id}")
                except ValueError as e:
                    st.error(str(e))

        confirm = st.checkbox(f"Tôi chắc chắn muốn xóa tin #{job_id}", key=f"confirm_job_{job_id}")
        if st.button("Xóa tin này", disabled=not confirm, key=f"delete_job_{job_id}"):
            repo.delete(job_id)
            done(f"Đã xóa tin #{job_id}")

    st.divider()
    st.subheader("Thêm tin mới")
    with st.form(f"add_job_{ver}"):
        new_job = job_fields({}, roles, skill_names)
        if st.form_submit_button("Thêm tin", type="primary"):
            try:
                new_id = repo.add(new_job)
                done(f"Đã thêm tin #{new_id}")
            except ValueError as e:
                st.error(str(e))

# ---------------- Tab 2: Kỹ năng ----------------
with tab_skills:
    skills_df = repo.list_skills()
    st.dataframe(skills_df.rename(columns={"name": "Kỹ năng", "category": "Nhóm", "so_tin": "Số tin"}),
                 hide_index=True, width="stretch", height=300)

    col_add, col_del = st.columns(2)
    with col_add:
        st.subheader("Thêm kỹ năng")
        categories = sorted(skills_df["category"].dropna().unique()) or ["Khác"]
        with st.form(f"add_skill_{ver}"):
            name = st.text_input("Tên kỹ năng")
            category = st.selectbox("Nhóm", categories)
            if st.form_submit_button("Thêm", type="primary"):
                if name.strip() == "":
                    st.error("Tên kỹ năng không được để trống")
                elif name.strip() in set(skills_df["name"]):
                    st.error("Kỹ năng này đã có")
                else:
                    repo.add_skill(name, category)
                    done(f"Đã thêm kỹ năng {name.strip()}")

    with col_del:
        st.subheader("Xóa kỹ năng")
        skill_labels = {row.id: f"{row.name} ({row.so_tin} tin)" for row in skills_df.itertuples()}
        skill_id = st.selectbox("Chọn kỹ năng", list(skill_labels), format_func=skill_labels.get)
        st.caption("Xóa kỹ năng sẽ gỡ nó khỏi mọi tin đang có kỹ năng đó.")
        confirm = st.checkbox("Tôi chắc chắn muốn xóa", key=f"confirm_skill_{ver}")
        if st.button("Xóa kỹ năng", disabled=not confirm):
            repo.delete_skill(skill_id)
            done(f"Đã xóa kỹ năng {skill_labels[skill_id]}")

# ---------------- Tab 3: Tài khoản ----------------
with tab_users:
    users_df = list_users(conn)
    st.dataframe(users_df.rename(columns={"username": "Tên đăng nhập", "full_name": "Họ tên",
                                          "role": "Vai trò", "created_at": "Ngày tạo"}),
                 hide_index=True, width="stretch")

    col_add, col_del = st.columns(2)
    with col_add:
        st.subheader("Tạo tài khoản")
        with st.form(f"add_user_{ver}"):
            username = st.text_input("Tên đăng nhập")
            full_name = st.text_input("Họ tên")
            password = st.text_input("Mật khẩu (ít nhất 6 ký tự)", type="password")
            role = st.selectbox("Vai trò", ["user", "admin"])
            if st.form_submit_button("Tạo", type="primary"):
                if username.strip() == "":
                    st.error("Tên đăng nhập không được để trống")
                else:
                    try:
                        create_user(conn, username, password, role, full_name)
                        done(f"Đã tạo tài khoản {username.strip()}")
                    except ValueError as e:
                        st.error(str(e))
                    except sqlite3.IntegrityError:
                        st.error("Tên đăng nhập đã tồn tại")

    with col_del:
        st.subheader("Xóa tài khoản")
        user_labels = {row.id: f"{row.username} ({row.role})" for row in users_df.itertuples()}
        del_id = st.selectbox("Chọn tài khoản", list(user_labels), format_func=user_labels.get)
        confirm = st.checkbox("Tôi chắc chắn muốn xóa", key=f"confirm_user_{ver}")
        if st.button("Xóa tài khoản", disabled=not confirm):
            try:
                delete_user(conn, del_id, current_user_id=user["id"])
                done(f"Đã xóa tài khoản {user_labels[del_id]}")
            except ValueError as e:
                st.error(str(e))