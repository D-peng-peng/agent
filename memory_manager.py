# -*- coding: utf-8 -*-
"""
智能体记忆管理：
- 文件命名规范：{智能体名称}_{用户名}_session_{session_id}.json
- 同一个 session 追加写；用户"新建对话"才开新 session（新文件名）
- 内容结构：[{role, content, ts}, ...]
"""
import os
import json
import uuid
from datetime import datetime
from config import MEMORIES_DIR

def _agent_file_dir(agent_name: str) -> str:
    d = os.path.join(MEMORIES_DIR, agent_name)
    os.makedirs(d, exist_ok=True)
    return d

def _session_path(agent_name: str, username: str, session_id: str) -> str:
    fname = f"{agent_name}_{username}_session_{session_id}.json"
    return os.path.join(_agent_file_dir(agent_name), fname)

def list_sessions(agent_name: str, username: str) -> list[str]:
    """列出该用户在该智能体上所有历史 session_id"""
    d = _agent_file_dir(agent_name)
    prefix = f"{agent_name}_{username}_session_"
    out = []
    for fn in os.listdir(d):
        if fn.startswith(prefix) and fn.endswith(".json"):
            sid = fn[len(prefix): -len(".json")]
            out.append(sid)
    out.sort()
    return out

def new_session() -> str:
    """新建对话 → 生成新的 session_id"""
    return uuid.uuid4().hex[:12]

def load_memory(agent_name: str, username: str, session_id: str) -> list[dict]:
    p = _session_path(agent_name, username, session_id)
    if not os.path.exists(p):
        return []
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []

def save_turn(agent_name: str, username: str, session_id: str,
              role: str, content: str):
    """追加一轮对话（不覆盖文件）"""
    history = load_memory(agent_name, username, session_id)
    history.append({
        "role": role,
        "content": content,
        "ts": datetime.now().isoformat(timespec="seconds"),
    })
    p = _session_path(agent_name, username, session_id)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

def delete_user_memories(username: str):
    """管理员删除某用户全部记忆文件"""
    import shutil
    for agent in os.listdir(MEMORIES_DIR):
        d = os.path.join(MEMORIES_DIR, agent)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if f"_{username}_session_" in fn:
                os.remove(os.path.join(d, fn))

def delete_session(agent_name: str, username: str, session_id: str):
    p = _session_path(agent_name, username, session_id)
    if os.path.exists(p):
        os.remove(p)