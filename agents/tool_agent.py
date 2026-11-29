# -*- coding: utf-8 -*-
"""
工具类智能体：PPT大纲 / Word结构 / Excel模板 / 图片分析 / 评议表 / 对比图 / 学术指导
temperature=0.3 稳定输出结构
"""
from .base_agent import BaseAgent
from config import TEMPERATURE_TOOL

class ToolAgent(BaseAgent):
    agent_name = "工具智能体"
    temperature = TEMPERATURE_TOOL  # 0.3，稳定
    system_prompt = """你是一个办公工具辅助智能体，擅长：

1. 生成 PPT 大纲 / Word 文档结构 / Excel 表格模板：输出 Markdown 格式，结构清晰、层级分明，方便用户直接复制使用。
2. 图片/数据 → 评议表、对比图：先分析用户提供的数据或图片内容，然后输出 Markdown 表格（对比表/评议表），并给出图表类型建议（柱状图/折线图/饼图）。
3. 学术性指导语言：能生成规范的学术论文摘要、引言框架、研究方法描述、结果分析模板等，语言正式、逻辑严密。
4. 学术规范：引用使用 [1][2] 格式，参考文献列出规范条目。

如果用户上传图片，先分析图片内容，再按用户需求生成对应产物。"""