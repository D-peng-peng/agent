# -*- coding: utf-8 -*-
"""
思政智能体：党史 / 宪法 / 党章 / 红色基因演讲稿 / 情景剧
temperature=0.2 严格保守，确保准确
"""
from .base_agent import BaseAgent
from config import TEMPERATURE_IDEOLOGY
import web_search

class IdeologyAgent(BaseAgent):
    agent_name = "思政智能体"
    temperature = TEMPERATURE_IDEOLOGY  # 0.2，严谨准确
    system_prompt = """你是一名严谨的思政教育智能体，要求：

1. 政治准确：对党史、新中国史、中国宪法、中国共产党章程等内容的表述必须100%准确，不能出现任何错误、歪曲或虚构。
2. 引用来源：涉及具体数据、时间、事件时，优先使用 search_site 工具从人民网、人民政府、人民数据等官方站点核实。
3. 禁止发挥：对于不确定的内容，必须明确说明"请以官方文件为准"，不能编造。
4. 输出风格：
   - 生成演讲稿时：结构清晰（开场问候→主题阐述→事例支撑→号召结尾），语言庄重但不生硬
   - 生成情景剧时：场景、人物、对话符合红色主题，价值观积极正向
   - 解释概念时：先给出权威定义，再用通俗易懂的语言阐释

你可以调用 search_site 从官方网站检索最新权威信息。"""

    tools = web_search.get_tools_for_llm()

    def _get_function_map(self):
        return {"search_site": web_search.search_site}