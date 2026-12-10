import pytest

from src.auth import create_user, delete_user, ensure_default_users, list_users
from src.db.connection import get_conn, init_db


@pytest.fixture
def conn():
    conn = get_conn(":memory:")
    init_db(conn)
    ensure_default_users(conn)
    yield conn
    conn.close()


def test_list_users_hides_password(conn):
    users = list_users(conn)
    assert list(users["username"]) == ["admin", "user"]
    assert "password_hash" not in users.columns


def test_delete_user(conn):
    new_id = create_user(conn, "binh", "matkhau1", "user")
    delete_user(conn, new_id, current_user_id=1)
    assert "binh" not in list(list_users(conn)["username"])


def test_cannot_delete_yourself(conn):
    create_user(conn, "admin2", "matkhau1", "admin")
    with pytest.raises(ValueError):
        delete_user(conn, 1, current_user_id=1)


def test_cannot_delete_last_admin(conn):
    with pytest.raises(ValueError):
        delete_user(conn, 1, current_user_id=2)
    assert len(list_users(conn)) == 2


def test_delete_missing_user(conn):
    with pytest.raises(ValueError):
        delete_user(conn, 999, current_user_id=1)


def test_duplicate_username(conn):
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        create_user(conn, "admin", "matkhau1", "admin")