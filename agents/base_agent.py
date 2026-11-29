# -*- coding: utf-8 -*-
"""
智能体基类：所有 agent 继承它
统一能力：聊天 + 记忆读写 + 工具调用 + 图片校验
全新文件，不修改原有任何代码
"""
import json
import os
from openai import OpenAI
from config import (
    LLM_API_KEY, LLM_BASE_URL, LLM_MODEL,
    ALLOWED_IMAGE_EXT, ALLOWED_IMAGE_MIME, MAX_IMAGE_SIZE_MB,
    ALLOW_ANY_IMAGE_FORMAT,  # 新增：允许任意格式开关
)
from memory_manager import load_memory, save_turn, new_session
import database

class BaseAgent:
    agent_name: str = "base"
    temperature: float = 0.7
    system_prompt: str = "你是一个 helpful 的智能体。"
    tools: list[dict] = []

    def __init__(self, username: str, session_id: str | None = None):
        self.username = username
        self.session_id = session_id or new_session()
        self.client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
        self.model = LLM_MODEL

    def _get_function_map(self) -> dict:
        return {}

    def validate_image(self, file_name: str, content_type: str = "", size_bytes: int = 0) -> str:
        # 如果允许任意格式，跳过格式校验，只校验大小
        if not ALLOW_ANY_IMAGE_FORMAT:
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in ALLOWED_IMAGE_EXT:
                return f"仅支持指定图片格式（当前扩展名: {ext}）"
            if content_type and content_type not in ALLOWED_IMAGE_MIME:
                return f"仅支持指定图片 MIME（当前: {content_type}）"
        if size_bytes > MAX_IMAGE_SIZE_MB * 1024 * 1024:
            return f"图片超过 {MAX_IMAGE_SIZE_MB}MB 限制（当前: {size_bytes/1024/1024:.1f}MB）"
        return ""

    def _build_messages(self, user_text: str, image_data_url: str | None = None) -> list[dict]:
        # 先不加 history，排除脏数据干扰（多模态对历史格式很敏感）
        history = load_memory(self.agent_name, self.username, self.session_id)
        messages = [{"role": "system", "content": self.system_prompt}]
        # 只加最近 2 轮历史，且强制 content 是字符串（防止历史里混入 list 格式）
        for turn in history[-2:]:
            c = turn.get("content", "")
            if isinstance(c, list):
                # 如果历史里存了多模态 list，只取 text
                texts = [x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text"]
                c = " ".join(texts)
            messages.append({"role": turn["role"], "content": str(c)})

        if image_data_url:
            user_content = [
                {"type": "text", "text": user_text or "请识别这张图片"},
                {"type": "image_url", "image_url": {"url": image_data_url}},
            ]
            print(f"[DEBUG] === 多模态模式 ===")
            print(f"[DEBUG] image_data_url 前缀: {image_data_url[:50]}...")
            print(f"[DEBUG] image_data_url 总长度: {len(image_data_url)}")
            print(f"[DEBUG] image_url url字典: {user_content[1]}")
            print(f"[DEBUG] 历史轮数: {len(history)}，只取最近 2 轮")
            messages.append({"role": "user", "content": user_content})
        else:
            print(f"[DEBUG] === 纯文本模式 ===")
            print(f"[DEBUG] 历史轮数: {len(history)}")
            messages.append({"role": "user", "content": user_text})
        print(f"[DEBUG] 最后一条 message content 类型: {type(messages[-1]['content']).__name__}")
        print(f"[DEBUG] messages 总条数: {len(messages)}")
        return messages

    def chat(self, user_text: str, image_base64_data_url: str | None = None) -> str:
        messages = self._build_messages(user_text, image_base64_data_url)
        kwargs = dict(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            stream=False,
        )
        if self.tools:
            kwargs["tools"] = self.tools

        try:
            resp = self.client.chat.completions.create(**kwargs)
        except Exception as e:
            return f"❌ 模型调用失败：{e}"

        msg = resp.choices[0].message
        function_map = self._get_function_map()

        for _ in range(3):
            if not msg.tool_calls:
                break
            messages.append(msg)
            for tc in msg.tool_calls:
                func = function_map.get(tc.function.name)
                if not func:
                    tool_result = json.dumps({"error": f"未找到工具 {tc.function.name}"}, ensure_ascii=False)
                else:
                    try:
                        args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                        tool_result = func(**args)
                    except Exception as e:
                        tool_result = json.dumps({"error": str(e)}, ensure_ascii=False)
                messages.append({
                    "role": "tool", "tool_call_id": tc.id,
                    "content": str(tool_result)
                })
            resp = self.client.chat.completions.create(
                model=self.model, messages=messages,
                temperature=self.temperature, stream=False,
            )
            msg = resp.choices[0].message

        reply = (msg.content or "").strip()

        save_turn(self.agent_name, self.username, self.session_id, "user", user_text)
        save_turn(self.agent_name, self.username, self.session_id, "assistant", reply)
        database.append_chat_log(self.username, self.agent_name, self.session_id, "user", user_text)
        database.append_chat_log(self.username, self.agent_name, self.session_id, "assistant", reply)

        return reply

    def new_chat(self):
        self.session_id = new_session()

    def list_sessions(self) -> list[str]:
        from memory_manager import list_sessions
        return list_sessions(self.agent_name, self.username)

    def load_session(self, session_id: str):
        self.session_id = session_id