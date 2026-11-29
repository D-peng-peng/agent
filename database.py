# -*- coding: utf-8 -*-
"""
SQLite 用户 / 权限 / 登录态管理
管理员权限：查看所有对话、暂停/恢复用户、删除用户数据、修改代码
普通用户：仅登录、使用智能体
"""
import sqlite3
import os
import hashlib
from datetime import datetime
from config import DB_PATH, DEFAULT_ADMIN

def _hash(pwd: str) -> str:
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT UNIQUE NOT NULL,   -- 用户登录姓名
            password     TEXT NOT NULL,
            role         TEXT NOT NULL DEFAULT 'user',  -- admin / user
            status       TEXT NOT NULL DEFAULT 'active',-- active / paused
            created_at   TEXT NOT NULL,
            last_login   TEXT
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS chat_logs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT NOT NULL,
            agent_name   TEXT NOT NULL,
            session_id   TEXT NOT NULL,
            role         TEXT NOT NULL,   -- user / assistant
            content      TEXT NOT NULL,
            created_at   TEXT NOT NULL
        )
    """)
    # 插入默认管理员（如已存在则忽略）
    try:
        c.execute(
            "INSERT INTO users (username, password, role, status, created_at) VALUES (?,?,?,?,?)",
            (DEFAULT_ADMIN["username"], _hash(DEFAULT_ADMIN["password"]),
             "admin", "active", datetime.now().isoformat(timespec="seconds"))
        )
    except sqlite3.IntegrityError:
        pass
    conn.commit()
    conn.close()

# ============ 认证 ============
def authenticate(username: str, password: str) -> dict | None:
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE username=? AND password=?",
        (username, _hash(password))
    ).fetchone()
    if not row:
        conn.close(); return None
    if row["status"] != "active":
        conn.close(); return {"paused": True, "username": row["username"]}
    conn.execute(
        "UPDATE users SET last_login=? WHERE id=?",
        (datetime.now().isoformat(timespec="seconds"), row["id"])
    )
    conn.commit(); conn.close()
    return dict(row)

def create_user(username: str, password: str, role: str = "user") -> bool:
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO users (username, password, role, status, created_at) VALUES (?,?,?,?,?)",
            (username, _hash(password), role, "active",
             datetime.now().isoformat(timespec="seconds"))
        )
        conn.commit(); ok = True
    except sqlite3.IntegrityError:
        ok = False
    conn.close()
    return ok

def list_users() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT id, username, role, status, created_at, last_login FROM users").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def set_user_status(username: str, status: str):
    """status: active / paused"""
    conn = get_conn()
    conn.execute("UPDATE users SET status=? WHERE username=?", (status, username))
    conn.commit(); conn.close()

def delete_user(username: str):
    """彻底删除用户 + 他的所有对话日志"""
    conn = get_conn()
    conn.execute("DELETE FROM chat_logs WHERE username=?", (username,))
    conn.execute("DELETE FROM users WHERE username=?", (username,))
    conn.commit(); conn.close()

def append_chat_log(username: str, agent_name: str, session_id: str,
                    role: str, content: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO chat_logs (username, agent_name, session_id, role, content, created_at) VALUES (?,?,?,?,?,?)",
        (username, agent_name, session_id, role, content,
         datetime.now().isoformat(timespec="seconds"))
    )
    conn.commit(); conn.close()

def query_chat_logs(username: str | None = None,
                    agent_name: str | None = None,
                    session_id: str | None = None,
                    limit: int = 500) -> list[dict]:
    """只有管理员能查全体；普通用户调时传自己的 username 即可返回自己的。"""
    sql = "SELECT * FROM chat_logs WHERE 1=1"
    args = []
    if username:   sql += " AND username=?";     args.append(username)
    if agent_name: sql += " AND agent_name=?";   args.append(agent_name)
    if session_id: sql += " AND session_id=?";   args.append(session_id)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    conn = get_conn()
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_user_data_path(username: str) -> str:
    """返回该用户专属数据目录（管理员可删此目录下所有文件实现删除用户数据）"""
    from config import MEMORIES_DIR
    p = os.path.join(MEMORIES_DIR, username)
    os.makedirs(p, exist_ok=True)
    return p