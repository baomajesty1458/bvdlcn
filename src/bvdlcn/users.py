"""Người dùng, vai trò và phiên đăng nhập của API BVDLCN.

Lưu ở một file SQLite chung (mặc định data/users.sqlite, đổi bằng BVDLCN_USERS_DB), không nằm trong thư mục khách hàng.
Vai trò: admin (mọi khách hàng), consultant (khách hàng được gán, được ghi), viewer (khách hàng được gán, chỉ đọc)."""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from . import config

ROLES = ("admin", "consultant", "viewer")
SESSION_HOURS = 12
IDLE_MINUTES = 30  # không thao tác quá 30 phút thì phiên hết hạn (dữ liệu cá nhân, máy dùng chung)
# Mật khẩu phổ biến hay gặp trong các vụ lộ dữ liệu (đủ dài 10 ký tự nên lọt qua kiểm tra độ dài).
COMMON_PASSWORDS = {
    "1234567890", "0123456789", "12345678910", "123456789a", "a123456789", "1234567890a", "qwertyuiop", "1q2w3e4r5t",
    "1qaz2wsx3edc", "password123", "password1234", "passw0rd123", "admin12345", "admin123456", "administrator",
    "abc1234567", "abcd123456", "abcdefghij", "iloveyou123", "matkhau123", "matkhau1234", "matkhaumoi",
    "123456789@", "qwerty1234", "qwerty12345", "asdfghjkl1", "zxcvbnm123", "11111111111", "0000000000",
    "1111111111", "abc@123456", "admin@1234", "welcome123", "changeme123", "letmein123", "vietnam123",
}
_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY COLLATE NOCASE,
    pw_hash TEXT NOT NULL,
    role TEXT NOT NULL,
    tenants TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    username TEXT NOT NULL,
    expires TEXT NOT NULL,
    last_seen TEXT
);
CREATE TABLE IF NOT EXISTS security_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    event TEXT NOT NULL,
    username TEXT,
    ip TEXT,
    detail TEXT
);
"""


def db_path() -> Path:
    return Path(os.environ.get("BVDLCN_USERS_DB") or config.DATA_DIR / "users.sqlite")


@contextmanager
def _conn():
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        if "last_seen" not in {r[1] for r in conn.execute("PRAGMA table_info(sessions)")}:  # DB tạo từ bản cũ
            conn.execute("ALTER TABLE sessions ADD COLUMN last_seen TEXT")
        yield conn
        conn.commit()
    finally:
        conn.close()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT).hex()}"


def _check(password: str, stored: str) -> bool:
    _, salt, digest = stored.split("$")
    got = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT).hex()
    return secrets.compare_digest(got, digest)


_DUMMY = hash_password(secrets.token_hex(8))  # băm giả khi sai tên đăng nhập, để thời gian phản hồi như nhau


def _user(row) -> dict | None:
    return row and {"username": row["username"], "role": row["role"], "tenants": json.loads(row["tenants"])}


def save_user(username: str, role: str, tenants: list[str] | None = None, password: str | None = None) -> dict:
    """Tạo mới (bắt buộc có mật khẩu) hoặc cập nhật vai trò/khách hàng; mật khẩu None thì giữ nguyên."""
    username = username.strip()
    if not username or len(username) > 64:
        raise ValueError("Tên đăng nhập 1–64 ký tự")
    if role not in ROLES:
        raise ValueError(f"Vai trò phải là một trong {ROLES}")
    if password is not None:
        check_password(username, password)
    tenants = sorted(set(tenants or []))
    with _conn() as c:
        exists = c.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone()
        if not exists and password is None:
            raise ValueError("Người dùng mới cần mật khẩu")
        if exists:
            c.execute("UPDATE users SET role=?, tenants=? WHERE username=?", (role, json.dumps(tenants), username))
            if password is not None:
                c.execute("UPDATE users SET pw_hash=? WHERE username=?", (hash_password(password), username))
                c.execute("DELETE FROM sessions WHERE username=?", (username,))  # đổi mật khẩu thì đăng xuất mọi nơi
        else:
            c.execute("INSERT INTO users VALUES (?,?,?,?)", (username, hash_password(password), role, json.dumps(tenants)))
        return _user(c.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone())


def delete_user(username: str) -> bool:
    with _conn() as c:
        c.execute("DELETE FROM sessions WHERE username=?", (username,))
        return c.execute("DELETE FROM users WHERE username=?", (username,)).rowcount > 0


def list_users() -> list[dict]:
    with _conn() as c:
        return [_user(r) for r in c.execute("SELECT * FROM users ORDER BY username")]


def login(username: str, password: str) -> tuple[str, dict] | None:
    """Trả (session token, user) nếu đúng mật khẩu."""
    with _conn() as c:
        row = c.execute("SELECT * FROM users WHERE username=?", (username.strip(),)).fetchone()
        ok = _check(password, row["pw_hash"] if row else _DUMMY)
        if not (row and ok):
            return None
        token = secrets.token_urlsafe(32)
        now = datetime.now()
        c.execute("DELETE FROM sessions WHERE expires < ?", (now.isoformat(),))
        c.execute("INSERT INTO sessions VALUES (?,?,?,?)",
                  (_digest(token), row["username"], (now + timedelta(hours=SESSION_HOURS)).isoformat(), now.isoformat()))
        return token, _user(row)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()  # chỉ lưu băm của token, lộ file DB không dùng lại được phiên


def session_user(token: str) -> dict | None:
    """Người dùng của phiên còn hạn; phiên bỏ không quá IDLE_MINUTES bị xóa. Gia hạn mốc hoạt động tối đa mỗi phút một lần."""
    now = datetime.now()
    with _conn() as c:
        row = c.execute("SELECT u.*, s.last_seen FROM sessions s JOIN users u ON u.username = s.username "
                        "WHERE s.token_hash=? AND s.expires > ?", (_digest(token), now.isoformat())).fetchone()
        if not row:
            return None
        seen = datetime.fromisoformat(row["last_seen"]) if row["last_seen"] else now
        if now - seen > timedelta(minutes=IDLE_MINUTES):
            c.execute("DELETE FROM sessions WHERE token_hash=?", (_digest(token),))
            return None
        if now - seen > timedelta(minutes=1):
            c.execute("UPDATE sessions SET last_seen=? WHERE token_hash=?", (now.isoformat(), _digest(token)))
        return _user(row)


def check_password(username: str, password: str) -> None:
    """Chặn mật khẩu ngắn, phổ biến, chỉ gồm số, ít ký tự khác nhau hoặc chứa tên đăng nhập."""
    p = password.lower()
    if len(password) < 10:
        raise ValueError("Mật khẩu tối thiểu 10 ký tự")
    if p in COMMON_PASSWORDS or password.isdigit() or len(set(p)) < 5:
        raise ValueError("Mật khẩu quá dễ đoán, hãy chọn mật khẩu khác")
    if username.strip().lower() in p:
        raise ValueError("Mật khẩu không được chứa tên đăng nhập")


def log_event(event: str, username: str | None = None, ip: str | None = None, detail: str = "") -> None:
    """Nhật ký bảo mật: đăng nhập sai, bị khóa, bị chặn quyền, đăng nhập/đăng xuất."""
    with _conn() as c:
        c.execute("INSERT INTO security_log(at, event, username, ip, detail) VALUES (?,?,?,?,?)",
                  (datetime.now().isoformat(timespec="seconds"), event, (username or "")[:64], ip, detail[:300]))


def security_log(limit: int = 200) -> list[dict]:
    with _conn() as c:
        rows = c.execute("SELECT at, event, username, ip, detail FROM security_log ORDER BY id DESC LIMIT ?", (limit,))
        return [dict(r) for r in rows]


def logout(token: str) -> None:
    with _conn() as c:
        c.execute("DELETE FROM sessions WHERE token_hash=?", (_digest(token),))


def can_access(user: dict, tenant: str) -> bool:
    return user["role"] == "admin" or tenant in user["tenants"]
