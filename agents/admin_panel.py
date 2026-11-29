# -*- coding: utf-8 -*-
"""
管理员后台：用户管理 + 对话查看 + 代码热修改 + 数据删除
⚠️ 仅 role=admin 才能调用
"""
import os
import shutil
import database
import memory_manager
from config import BASE_DIR, MEMORIES_DIR

# ================================================================
# 用户管理
# ================================================================
def list_all_users() -> list[dict]:
    """列出所有用户（含管理员）"""
    return database.list_users()

def create_new_user(username: str, password: str, role: str = "user") -> tuple[bool, str]:
    """管理员创建新用户"""
    if not username or not password:
        return False, "用户名和密码不能为空"
    ok = database.create_user(username, password, role)
    if ok:
        return True, f"✅ 用户 {username} 创建成功"
    return False, f"❌ 创建失败：用户名 {username} 可能已存在"

def pause_user(username: str) -> str:
    database.set_user_status(username, "paused")
    return f"✅ 用户 {username} 已暂停使用"

def resume_user(username: str) -> str:
    database.set_user_status(username, "active")
    return f"✅ 用户 {username} 已恢复使用"

def delete_user_data(username: str) -> str:
    """彻底删除用户：DB记录 + 全部记忆文件"""
    database.delete_user(username)
    memory_manager.delete_user_memories(username)
    return f"✅ 用户 {username} 的全部数据已彻底删除"

# ================================================================
# 对话查看（仅管理员）
# ================================================================
def view_all_chat_logs(username_filter: str = "",
                       agent_filter: str = "",
                       limit: int = 200) -> list[dict]:
    """管理员查看对话日志（可按用户/智能体筛选）"""
    return database.query_chat_logs(
        username=username_filter or None,
        agent_name=agent_filter or None,
        limit=limit,
    )

# ================================================================
# 代码热修改（让管理员能在后台改 agent prompt / temperature 等）
# ================================================================
AGENT_FILES = {
    "思政智能体":    os.path.join(BASE_DIR, "agent", "ideology_agent.py"),
    "工具智能体":    os.path.join(BASE_DIR, "agent", "tool_agent.py"),
    "心理智能体":    os.path.join(BASE_DIR, "agent", "psychology_agent.py"),
    "基类":          os.path.join(BASE_DIR, "agent", "base_agent.py"),
    "网站工具":      os.path.join(BASE_DIR, "web_search.py"),
}

def get_agent_file_content(name: str) -> tuple[bool, str]:
    """读取某个智能体源码"""
    path = AGENT_FILES.get(name)
    if not path:
        return False, f"未找到文件：{name}"
    if not os.path.exists(path):
        return False, f"文件不存在：{path}"
    with open(path, "r", encoding="utf-8") as f:
        return True, f.read()

def save_agent_file_content(name: str, new_content: str) -> tuple[bool, str]:
    """保存修改后的源码"""
    path = AGENT_FILES.get(name)
    if not path:
        return False, f"未找到文件：{name}"
    try:
        # 先做语法检查
        import py_compile, tempfile
        with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False, encoding="utf-8") as tf:
            tf.write(new_content)
            tmp = tf.name
        py_compile.compile(tmp, doraise=True)
        os.remove(tmp)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        return True, f"✅ {name} 代码已更新（语法检查通过）"
    except py_compile.PyCompileError as e:
        return False, f"❌ 语法错误，修改未保存：{e}"
    except Exception as e:
        return False, f"❌ 保存失败：{e}"

# ================================================================
# 数据统计
# ================================================================
def get_system_stats() -> dict:
    users = database.list_users()
    active_users = [u for u in users if u["status"] == "active"]
    # 记忆文件数
    memory_files = 0
    if os.path.exists(MEMORIES_DIR):
        for root, _, files in os.walk(MEMORIES_DIR):
            memory_files += sum(1 for f in files if f.endswith(".json"))
    return {
        "总用户数": len(users),
        "活跃用户数": len(active_users),
        "暂停用户数": len(users) - len(active_users),
        "记忆文件总数": memory_files,
    }

if __name__ == "__main__":
    # 命令行自测
    print("=" * 50)
    print("🛠 管理员后台自测")
    print("=" * 50)
    print("📊 系统统计:", get_system_stats())
    print("\n👥 用户列表:")
    for u in list_all_users():
        print(f"  [{u['role']:6s}] {u['username']:15s} 状态={u['status']}")
    print("\n📁 可热修改文件:", list(AGENT_FILES.keys()))