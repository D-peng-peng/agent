# -*- coding: utf-8 -*-
"""
Streamlit 主入口
启动命令: py -m streamlit run app.py
"""
import streamlit as st
import os
import base64
import database
import memory_manager
from config import (
    SESSION_KEY_USER, UPLOADS_DIR,
    ALLOWED_IMAGE_EXT, MAX_IMAGE_SIZE_MB,
)
from admin_panel import (
    list_all_users, create_new_user, pause_user, resume_user,
    delete_user_data, view_all_chat_logs, get_agent_file_content,
    save_agent_file_content, get_system_stats, import_from_excel_bytes,
)
from agents.ideology_agent import IdeologyAgent
from agents.tool_agent import ToolAgent
from agents.psychology_agent import PsychologyAgent

AGENTS = {
    "思政智能体": IdeologyAgent,
    "工具智能体": ToolAgent,
    "心理智能体": PsychologyAgent,
}
AGENT_ICONS = {"思政智能体":"🎖️","工具智能体":"🛠️","心理智能体":"💝"}
AGENT_DESC  = {
    "思政智能体": "党史 · 宪法 · 党章 · 红色基因",
    "工具智能体": "PPT · Word · Excel · 学术指导",
    "心理智能体": "心理疏导 · 情绪支持 · 学术报告",
}

def read_doc(file):
    if file is None:
        return None
    name = file.name.lower()
    file.seek(0)
    try:
        text_ext = ('.txt', '.md', '.csv', '.json', '.xml', '.html', '.py', '.js', '.log')
        if name.endswith(text_ext):
            raw = file.read()
            for enc in ('utf-8', 'gbk', 'gb2312', 'latin-1'):
                try:
                    return raw.decode(enc)
                except Exception:
                    continue
            return raw.decode('utf-8', errors='replace')
        elif name.endswith('.pdf'):
            import pdfplumber
            file.seek(0)
            with pdfplumber.open(file) as pdf:
                return '\n'.join((p.extract_text() or '') for p in pdf.pages)
        elif name.endswith('.docx'):
            from docx import Document
            file.seek(0)
            doc = Document(file)
            return '\n'.join(p.text for p in doc.paragraphs if p.text.strip())
        else:
            return None
    except ImportError as e:
        return f"⚠️ 请先安装依赖：py -m pip install pdfplumber python-docx"
    except Exception as e:
        return f"⚠️ 读取失败：{e}"

# ============ 深色科技感 CSS（Kimi 风格） ============
TECH_CSS = r"""
<style>
/* 全局：深空背景 + 网格纹理 */
.stApp { background: #060a14 !important; }
.stApp::before {
    content:''; position:fixed; inset:0; z-index:-1;
    background:
        radial-gradient(ellipse at 20% 0%, rgba(0,212,255,.08), transparent 50%),
        radial-gradient(ellipse at 80% 100%, rgba(139,92,246,.10), transparent 50%),
        linear-gradient(rgba(0,212,255,.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0,212,255,.03) 1px, transparent 1px);
    background-size: auto, auto, 40px 40px, 40px 40px;
}
.block-container {
    background: rgba(15,20,32,0.65) !important;
    border: 1px solid rgba(0,212,255,.08);
    border-radius: 18px;
    padding: 28px 32px !important;
    /* 去掉 backdrop-filter，这是性能杀手 */
    box-shadow: 0 0 60px rgba(0,212,255,.04) inset;
    /* 开启 GPU 加速滚动 */
    transform: translateZ(0);
    will-change: auto;
}
/* 侧边栏：深色毛玻璃 */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0d1220 0%, #0a0f1a 100%) !important;
    border-right: 1px solid rgba(0,212,255,.12);
}
[data-testid="stSidebar"] .block-container {
    background: transparent !important; border:none !important; box-shadow:none !important;
    padding:20px 14px !important; text-align:center;
}
[data-testid="stSidebar"] * { color: #c8d0e0 !important; }
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 { color:#fff !important; }
/* 侧边栏 radio：居中 + 卡片样式 */
[data-testid="stSidebar"] [data-testid="stRadio"] { display:flex; flex-direction:column; align-items:center; width:100%; }
[data-testid="stSidebar"] [role="radiogroup"] { display:flex !important; flex-direction:column !important; align-items:center !important; gap: 8px; width:100%; }
[data-testid="stSidebar"] [role="radiogroup"] label {
    display:flex !important; align-items:center !important; justify-content:center !important;
    width:100%; padding: 8px 12px; gap: 10px;
}
[data-testid="stSidebar"] [role="radiogroup"] label span {
    text-align:center !important;
}
/* 侧边栏 divider */
[data-testid="stSidebar"] hr { border-color: rgba(0,212,255,.15); margin: 12px 0; }
/* 侧边栏 文字居中 */
[data-testid="stSidebar"] .stMarkdown,
[data-testid="stSidebar"] .stCaption,
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] h4, [data-testid="stSidebar"] h5, [data-testid="stSidebar"] h6 {
    text-align:center !important; justify-content:center; width:100%;
}
/* 侧边栏非 radio 的 label 居中 */
[data-testid="stSidebar"] label:not([for*="radio"]) { text-align:center !important; }
/* 侧边栏按钮 */
[data-testid="stSidebar"] .stButton>button { border-radius: 12px !important; font-size: 13px !important; padding: 8px 10px !important; }
/* 侧边栏选中的 radio 卡片 */
[data-testid="stSidebar"] .st-bv { background: rgba(0,212,255,.12) !important; border-radius: 10px; border: 1px solid rgba(0,212,255,.2); }
/* 输入框：深色 */
.stTextInput>div>div>input, .stPasswordInput>div>div>input,
.stTextArea>div>div>textarea {
    background: rgba(0,212,255,.05) !important;
    border: 1px solid rgba(0,212,255,.2) !important;
    color: #e0e6f0 !important; border-radius: 10px;
}
.stTextInput>div>div>input:focus { border-color:#00d4ff !important; box-shadow:0 0 0 2px rgba(0,212,255,.15); }
/* 按钮：霓虹 */
.stButton>button {
    background: linear-gradient(135deg,#00d4ff,#8b5cf6) !important;
    color:white !important; border:none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    box-shadow: 0 0 20px rgba(0,212,255,.25);
    transition: all .2s;
}
.stButton>button:hover { transform:translateY(-1px); box-shadow:0 0 30px rgba(0,212,255,.45); }
/* 选中的 radio */
.st-bv { background: rgba(0,212,255,.08) !important; }
/* metric 卡：霓虹发光 */
[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(0,212,255,.08), rgba(139,92,246,.08));
    border: 1px solid rgba(0,212,255,.2);
    border-radius: 14px;
    padding: 14px 18px;
    backdrop-filter: blur(10px);
}
[data-testid="stMetric"] label, [data-testid="stMetric"] [data-testid="stMetricValue"] { color:#fff !important; }
/* tabs */
.stTabs [data-baseweb="tab-list"] { border-bottom: 1px solid rgba(0,212,255,.15); }
.stTabs [data-baseweb="tab"] { color:#8899aa !important; }
.stTabs [aria-selected="true"] { color:#00d4ff !important; }
.stTabs [aria-selected="true"]::after {
    content:''; display:block; height:2px; background:linear-gradient(90deg,#00d4ff,#8b5cf6);
    border-radius:2px; margin-top:4px;
}
/* 聊天消息 */
.stChatMessage {
    border-radius: 14px;
    background: transparent;
}
[data-testid="stChatMessage"] > div { border-radius: 14px; padding: 14px 18px; }
.stChatMessage.user [data-testid="stChatMessage"] > div {
    background: linear-gradient(135deg, rgba(0,212,255,.12), rgba(0,212,255,.05));
    border: 1px solid rgba(0,212,255,.25);
}
.stChatMessage.assistant [data-testid="stChatMessage"] > div {
    background: linear-gradient(135deg, rgba(139,92,246,.10), rgba(139,92,246,.04));
    border: 1px solid rgba(139,92,246,.25);
}
/* 聊天输入框 */
[data-testid="stChatInput"] textarea {
    background: rgba(0,212,255,.05) !important;
    border: 1px solid rgba(0,212,255,.25) !important;
    border-radius: 16px !important;
    color: #e0e6f0 !important;
}
/* file_uploader */
[data-testid="stFileUploader"] section {
    background: rgba(0,212,255,.05) !important;
    border: 2px dashed rgba(0,212,255,.25) !important;
    border-radius: 14px !important;
}
/* dataframe */
[data-testid="stDataFrame"] table,
[data-testid="stTable"] table {
    background: rgba(20,26,40,.6) !important;
    border-radius: 10px; overflow:hidden;
}
/* 隐藏 Streamlit 默认装饰：保留 header（侧边栏 toggle 在里面），但让它透明 */
#MainMenu, footer { visibility:hidden !important; height:0 !important; }
[data-testid="stHeader"] {
    background: transparent !important;
    height: 0 !important;
}
[data-testid="stHeader"] > div {
    background: transparent !important;
    padding-top: 0 !important;
}
[data-testid="stSidebarNav"] { display:none; }
/* 滚条 */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(0,212,255,.3); border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: rgba(0,212,255,.5); }
/* 动画：发光脉冲 */
@keyframes pulse-glow {
    0%,100% { box-shadow: 0 0 20px rgba(0,212,255,.25); }
    50%     { box-shadow: 0 0 40px rgba(0,212,255,.55); }
}
@keyframes floaty {
    0%,100% { transform: translateY(0); }
    50%     { transform: translateY(-6px); }
}
.glow-card { animation: pulse-glow 3s ease-in-out infinite; }
.floaty { animation: floaty 4s ease-in-out infinite; }
</style>
"""

def _apply_tech_theme():
    st.markdown(TECH_CSS, unsafe_allow_html=True)

# ================================================================
# 启动时初始化 DB
# ================================================================
def _init():
    database.init_db()

# ================================================================
# 登录页（Kimi 风格深色居中）
# ================================================================
def login_page():
    
    _apply_tech_theme()

    st.markdown('''
    <div style="display:flex;flex-direction:column;align-items:center;gap:6px;margin:50px auto 24px;max-width:360px">
        <div class="floaty" style="font-size:56px">🤖</div>
        <div style="font-size:24px;font-weight:700;color:#fff;letter-spacing:1px">多智能体学生成长助手</div>
        <div style="background:linear-gradient(90deg,#00d4ff,#8b5cf6);-webkit-background-clip:text;-webkit-text-fill-color:transparent;font-size:12px;letter-spacing:3px">IDEOLOGY · TOOL · PSYCHOLOGY</div>
    </div>
    ''', unsafe_allow_html=True)
    st.markdown('''
    <style>
        .block-container {
            min-height: 100vh;
            background: transparent !important;
            border: none !important;
            box-shadow: none !important;
            padding-top: 20px !important;
        }
        [data-testid="stForm"] { max-width: 320px !important; margin: 0 auto !important; }
        [data-testid="stForm"] .stTextInput, [data-testid="stForm"] .stPasswordInput,
        [data-testid="stForm"] .stButton { max-width: 320px !important; }
        [data-testid="stExpander"] { max-width: 320px !important; margin: 0 auto !important; }
    </style>
    ''', unsafe_allow_html=True)
    with st.form("login_form", border=False):
        username = st.text_input("👤 姓名", placeholder="账号")
        password = st.text_input("🔒 密码", type="password", placeholder="密码")
        submitted = st.form_submit_button("🚀 登录", use_container_width=True)
        if submitted:
            if not username or not password:
                st.error("请填写姓名和密码")
            else:
                result = database.authenticate(username, password)
                if result is None:
                    st.error("❌ 用户名或密码错误")
                elif result.get("paused"):
                    st.warning(f"⚠️ 账号 {username} 已被暂停")
                else:
                    st.session_state[SESSION_KEY_USER] = {      
                        "username": result["username"],       
                        "role": result["role"], 
                    } 
                    st.success(f"✨ 欢迎回来，{result['username']}！")
                    st.rerun()
    
    with st.expander("💡 管理员默认", expanded=False):
        st.code("admin / admin123")

# ================================================================
# 对话界面（普通用户）
# ================================================================
def chat_page(user_info: dict):
    username = user_info["username"]
   
    _apply_tech_theme()

    # 侧边栏（深色科技）
    with st.sidebar:
        st.markdown(f"### 🤖 智能体助手")
        st.caption(f"👤 {username}" + ("  · 管理员" if user_info["role"]=="admin" else ""))
        st.divider()
        st.markdown("<div style='text-align:center'>**✨ 选择智能体**</div>", unsafe_allow_html=True)
        _, mid, _ = st.columns([1, 3, 1])
        with mid:
            agent_label = st.radio("x", list(AGENTS.keys()), index=0, label_visibility="collapsed")
        st.divider()
        st.markdown("**💬 会话**")
        key = f"current_session_{agent_label}"
        if key not in st.session_state:
            st.session_state[key] = memory_manager.new_session()
        if st.button("➕ 新建对话", use_container_width=True):
            st.session_state[key] = memory_manager.new_session()
            st.rerun()
        sessions = memory_manager.list_sessions(agent_label, username)
        if sessions:
            st.caption("历史")
            for sid in sessions[-6:]:
                if st.button(f"📌 ...{sid[-6:]}", key=f"s_{agent_label}_{sid}", use_container_width=True):
                    st.session_state[key] = sid
                    st.rerun()
        st.divider()
        if st.button("🚪 退出登录", use_container_width=True):
            for k in list(st.session_state.keys()):
                del st.session_state[k]
            st.rerun()

    AgentCls = AGENTS[agent_label]
    agent = AgentCls(username, st.session_state[key])

    # 顶部发光智能体卡片
    st.markdown(f'''
    <div class="glow-card" style="background:linear-gradient(135deg,rgba(0,212,255,.12),rgba(139,92,246,.12));
         border:1px solid rgba(0,212,255,.3);border-radius:18px;padding:20px 28px;margin-bottom:18px;
         display:flex;align-items:center;gap:20px">
        <div class="floaty" style="font-size:46px">{AGENT_ICONS.get(agent_label,'🤖')}</div>
        <div style="flex:1">
            <div style="font-size:20px;font-weight:700;color:#fff;letter-spacing:1px">{agent_label}</div>
            <div style="color:#8899aa;font-size:13px;margin-top:4px">{AGENT_DESC.get(agent_label,'')}</div>
        </div>
        <div style="text-align:right;color:#00d4ff;font-family:monospace;font-size:12px">
            SESSION<br><span style="font-size:14px">{agent.session_id}</span>
        </div>
    </div>
    ''', unsafe_allow_html=True)

    # ============ 首次进入：智能体自动打招呼 ============
    greeted_key = f"greeted_{agent.agent_name}_{username}"
    if greeted_key not in st.session_state:
        greet_map = {
            "思政智能体": f"👋 你好 {username}！我是思政智能体，专注党史、宪法、党章等领域。你可以问我任何红色基因相关的问题，或让我帮你写演讲稿、创作情景剧。请讲！",
            "工具智能体": f"👋 你好 {username}！我是工具智能体，能帮你生成 PPT 大纲、Word 文档结构、Excel 表格模板、评议表、对比图，也能分析你上传的图片。有什么需要？",
            "心理智能体": f"👋 你好 {username}！我是心理智能体，无论你最近压力大、情绪低落还是想聊聊天，我都在这里陪你。也可以让我帮你设计心理健康游戏方案、写心理学术报告。今天想聊点什么？",
        }
        st.session_state[greeted_key] = True
        with st.chat_message("assistant"):
            st.write(greet_map.get(agent.agent_name, f"👋 你好 {username}！我是{agent.agent_name}，很高兴为你服务！"))

    # ============ 显示历史对话 ============
    # 用 session_state 缓存避免每次 rerun 都从磁盘读
    history_cache_key = f"hist_{agent.agent_name}_{username}_{agent.session_id}"
    if history_cache_key not in st.session_state:
        st.session_state[history_cache_key] = memory_manager.load_memory(
            agent.agent_name, username, agent.session_id
        )
    history = st.session_state[history_cache_key]
    # 只渲染最近 50 条，防止超长 history 卡顿
    for turn in history[-50:]:
        with st.chat_message(turn["role"]):
            st.write(turn["content"])

    # ============ 文档上传 ============
    doc_pending_key = f"_pending_doc_{agent.session_id}"
    doc_fu_key1 = f"fu_doc1_{agent.session_id}"
    doc_fu_key2 = f"fu_doc2_{agent.session_id}"

    # 每次 rerun：检查两个 file_uploader，谁有新文件就搬到 pending
    for fu_k in (doc_fu_key1, doc_fu_key2):
        if st.session_state.get(fu_k) is not None:
            st.session_state[doc_pending_key] = st.session_state[fu_k]
            st.session_state[fu_k] = None

    doc_file_cur = st.session_state.get(doc_pending_key)

    c1, c2, c3 = st.columns([2, 1, 2])
    with c2:
        if doc_file_cur is None:
            # 没选过：显示上传按钮
            with st.popover("📎 上传文档", use_container_width=True):
                st.file_uploader(
                    "支持 txt / md / pdf / docx",
                    type=["txt", "md", "pdf", "docx"],
                    key=doc_fu_key1,
                )
        else:
            # 已选：显示文件名 + 重新选 + 删除
            st.markdown(
                f'<div style="text-align:center;color:#00d4ff;font-size:13px;padding:4px 0">📎 {doc_file_cur.name}</div>',
                unsafe_allow_html=True,
            )
            col_a, col_b = st.columns([1, 1])
            with col_a:
                with st.popover("🔄 重新选", use_container_width=True):
                    st.file_uploader(
                        "重新上传（会覆盖之前的）",
                        type=["txt", "md", "pdf", "docx"],
                        key=doc_fu_key2,
                    )
            with col_b:
                if st.button("🗑️ 删除", use_container_width=True):
                    st.session_state[doc_pending_key] = None
                    st.rerun()

    # ============ 聊天输入 ============
    prompt = st.chat_input(
        "输入你的问题...（可先点上面 📎 上传文档）",
        key=f"chat_{agent.session_id}",
    )

    if prompt is not None:
        # 读取文档内容
        doc_content = None
        if doc_file_cur is not None:
            doc_content = read_doc(doc_file_cur)
            doc_file_cur.seek(0)

        # 把文档拼进 prompt
        final_prompt = prompt
        if doc_content and not doc_content.startswith("⚠️"):
            final_prompt = f"【用户上传了文档 {doc_file_cur.name}，内容如下】\n{doc_content[:3000]}\n\n【用户的问题】{prompt}"
        elif doc_content and doc_content.startswith("⚠️"):
            st.warning(doc_content)

        with st.chat_message("user"):
            st.write(prompt)
            if doc_file_cur is not None:
                st.caption(f"📎 {doc_file_cur.name}")

        with st.chat_message("assistant"):
            with st.spinner("💭 思考中..."):
                try:
                    reply = agent.chat(final_prompt)
                except Exception as e:
                    reply = f"⚠️ 错误：{e}"
                    st.error(reply)
                    import traceback
                    st.expander("详细错误").code(traceback.format_exc())
                    return
            st.write(reply)

        # 刷新 history
        st.session_state[history_cache_key] = memory_manager.load_memory(
            agent.agent_name, username, agent.session_id
        )

        # 保存 agent 回复
        memory_manager.save_turn(agent.agent_name, username, agent.session_id, "assistant", reply)

        # 保存文档 + 清理 session
        if doc_file_cur is not None and doc_content and not doc_content.startswith("⚠️"):
            save_path = os.path.join(
                UPLOADS_DIR,
                f"{username}_{agent.agent_name}_{agent.session_id}_{doc_file_cur.name}"
            )
            with open(save_path, "wb") as f:
                doc_file_cur.seek(0)
                f.write(doc_file_cur.getvalue())
            if doc_pending_key in st.session_state:
                del st.session_state[doc_pending_key]
# ================================================================
# 管理员面板
# ================================================================
def admin_page(user_info: dict):
    if user_info["role"] != "admin":
        st.error("🚫 只有管理员能访问此页面")
        return
   
    _apply_tech_theme()

    st.markdown('''
    <div class="glow-card" style="background:linear-gradient(135deg,rgba(139,92,246,.12),rgba(0,212,255,.12));
         border:1px solid rgba(139,92,246,.3);border-radius:18px;padding:18px 26px;margin-bottom:18px;
         display:flex;align-items:center;gap:16px">
        <div style="font-size:36px">🛠</div>
        <div style="flex:1">
            <div style="font-size:20px;font-weight:700;color:#fff">管理员后台</div>
            <div style="color:#8899aa;font-size:12px">🔒 仅管理员可访问 · 所有操作留痕</div>
        </div>
    </div>
    ''', unsafe_allow_html=True)

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 概览", "👥 用户", "💬 对话", "📝 代码", "📥 导入",
    ])

    # Tab 1: 系统概览（霓虹 metric）
    with tab1:
        st.subheader("📊 系统概览")
        stats = get_system_stats()
        icons_map = {"总用户数":"👥","活跃用户数":"✅","暂停用户数":"⏸","记忆文件总数":"📁"}
        cols = st.columns(len(stats))
        for col, (k, v) in zip(cols, stats.items()):
            col.metric(f"{icons_map.get(k,'📊')} {k}", v)
        st.divider()
        st.info("左侧侧边栏切换页面 · Tab 页签管理功能 · 数据保存在本地 SQLite")

    # Tab 2: 用户管理
    with tab2:
        st.subheader("➕ 创建新用户")
        with st.form("create_user"):
            c1, c2, c3 = st.columns(3)
            new_name = c1.text_input("姓名/用户名")
            new_pwd  = c2.text_input("密码", type="password")
            new_role = c3.selectbox("角色", ["user", "admin"])
            if st.form_submit_button("创建"):
                ok, msg = create_new_user(new_name, new_pwd, new_role)
                (st.success if ok else st.error)(msg)

        st.divider()
        st.subheader("👥 用户列表")
        users = list_all_users()
        st.dataframe(users, use_container_width=True, hide_index=True)

        st.subheader("⚡ 操作用户")
        cols = st.columns(4)
        target = cols[0].selectbox(
            "选择用户",
            [u["username"] for u in users if u["username"] != user_info["username"]],
            key="op_user",
        )
        if cols[1].button("⏸ 暂停"):
            st.warning(pause_user(target))
        if cols[2].button("▶ 恢复"):
            st.success(resume_user(target))
        if cols[3].button("🗑 删除全部数据", type="primary"):
            st.session_state[f"confirm_del_{target}"] = True

        if st.session_state.get(f"confirm_del_{target}"):
            st.error(f"⚠️ 确认删除用户 {target} 的所有数据？此操作不可恢复！")
            c1, c2 = st.columns(2)
            if c1.button("✅ 确认删除"):
                st.success(delete_user_data(target))
                del st.session_state[f"confirm_del_{target}"]
                st.rerun()
            if c2.button("❌ 取消"):
                del st.session_state[f"confirm_del_{target}"]

    # Tab 3: 对话查看
    with tab3:
        st.caption("🔒 仅管理员可查看全体用户对话")
        all_users = [""] + [u["username"] for u in list_all_users()]
        all_agents = [""] + list(AGENTS.keys())
        c1, c2 = st.columns(2)
        u_filter = c1.selectbox("按用户筛选", all_users)
        a_filter = c2.selectbox("按智能体筛选", all_agents)
        limit = st.slider("显示条数", 50, 1000, 200)
        logs = view_all_chat_logs(u_filter, a_filter, limit)
        st.dataframe(logs, use_container_width=True, hide_index=True)

    # Tab 4: 代码热修改
    with tab4:
        st.subheader("📝 修改智能体源码（语法校验通过才保存）")
        files = {
            "思政智能体源码":    "思政智能体",
            "工具智能体源码":    "工具智能体",
            "心理智能体源码":    "心理智能体",
            "智能体基类源码":    "基类",
            "网站搜索工具":      "网站工具",
        }
        label = st.selectbox("选择要修改的文件", list(files.keys()))
        key = files[label]
        ok, content = get_agent_file_content(key)
        if ok:
            new_code = st.text_area(
                "源码编辑器", content,
                height=400, key=f"editor_{key}"
            )
            if st.button("💾 保存修改", key=f"save_{key}"):
                ok2, msg = save_agent_file_content(key, new_code)
                (st.success if ok2 else st.error)(msg)
                # 强制 Python 重新 import 使热修改生效
                if ok2:
                    import importlib, sys
                    for m in list(sys.modules.keys()):
                        if m.startswith("agents") or m == "web_search":
                            importlib.reload(sys.modules[m])
                    st.info("模块已热重载 ✅")
        else:
            st.error(content)

    # Tab 5: Excel 批量导入
    with tab5:
        st.subheader("📥 从 Excel 文件批量新增用户")
        st.caption("支持两种格式：① 带'姓名'+'密码'表头  ② 旧格式（列0=姓名，列1=工号当密码）")
        st.divider()
        uploaded = st.file_uploader("选择 Excel 文件", type=["xlsx", "xls"], key="excel_upload")
        if uploaded is not None:
            if st.button("🚀 开始导入", type="primary"):
                with st.spinner("导入中..."):
                    result = import_from_excel_bytes(uploaded.read())
                st.success(f"✅ 成功 {result['success']} 条 | ❌ 失败 {result['fail']} 条")
                with st.expander("📋 详细日志", expanded=True):
                    for m in result["messages"]:
                        st.write(m)
        st.divider()
        st.subheader("💡 Excel 格式模板")
        st.markdown("""
        **格式 A（推荐）**：第一行是表头
        | 姓名 | 密码 | 角色 |
        |------|------|------|
        | 陈小明 | 200105 | user |

        **格式 B（旧格式兼容）**：前两行为分类标识
        | 管理员 | 0 | ... |
        | 学生 | 0 | ... |
        | 陈小明 | 200105 | ... | ← 从这里开始，工号自动当密码
        """)

# ================================================================
# 主入口
# ================================================================
def main():
    _init()
    st.set_page_config(page_title="智能体助手", page_icon="🤖", layout="wide")

    user = st.session_state.get(SESSION_KEY_USER)
    if not user:
        login_page()
        return

    if user["role"] == "admin":
        with st.sidebar:
            st.markdown('<div style="text-align:center;margin-bottom:4px"><b>选择页面</b></div>', unsafe_allow_html=True)
            _, mid, _ = st.columns([1, 3, 1])
            with mid:
                page = st.radio(
                    "选择页面",
                    ["💬 智能体对话", "🛠 管理员后台"],
                    key="admin_page", label_visibility="collapsed",
                )
        if page == "💬 智能体对话":
            chat_page(user)
        else:
            admin_page(user)
    else:
        chat_page(user)

if __name__ == "__main__":
    main()