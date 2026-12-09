import os

import bcrypt


def hash_password(password):
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password, password_hash):
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_user(conn, username, password, role="user", full_name=""):
    if role not in ["admin", "user"]:
        raise ValueError("role phải là 'admin' hoặc 'user'")
    if len(password) < 6:
        raise ValueError("Mật khẩu cần ít nhất 6 ký tự")

    sql = "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)"
    cursor = conn.execute(sql, (username.strip(), hash_password(password), full_name, role))
    conn.commit()
    return cursor.lastrowid


def check_login(conn, username, password):
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
    if row is None:
        return None
    if not verify_password(password, row["password_hash"]):
        return None
    return {"id": row["id"], "username": row["username"], "full_name": row["full_name"], "role": row["role"]}


def ensure_default_users(conn):
    count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if count > 0:
        return
    admin_password = os.environ.get("ADMIN_PASSWORD", "admin123")
    user_password = os.environ.get("USER_PASSWORD", "user123")
    create_user(conn, "admin", admin_password, "admin", "Quản trị viên")
    create_user(conn, "user", user_password, "user", "Người dùng demo")