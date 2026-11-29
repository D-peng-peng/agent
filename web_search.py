# -*- coding: utf-8 -*-
"""
目标网站工具：知网 / 新闻 / 知乎 / 人民网 / 人民数据 / 人民政府 / 广东环境保护工程职业学院
全新文件，不修改原有任何代码
"""
import re
import json
import ssl
import requests
from config import ALLOWED_SITES

ssl._create_default_https_context = ssl._create_unverified_context

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}

def _clean(html: str) -> str:
    t = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    t = re.sub(r'<style[^>]*>.*?</style>', '', t, flags=re.DOTALL | re.IGNORECASE)
    t = re.sub(r'<[^>]+>', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def _get(url: str, timeout: int = 10) -> str:
    try:
        r = requests.get(url, headers=HEADERS, timeout=timeout)
        r.encoding = r.apparent_encoding or "utf-8"
        return r.text
    except Exception:
        return ""

def fetch_people_daily(keyword: str = "", page_size: int = 5) -> str:
    results = []
    html = _get("http://www.people.com.cn/")
    for m in re.finditer(
        r'<a[^>]*href="(http[^"]*people[^"]*)"[^>]*>(.*?)</a>',
        html, re.DOTALL
    ):
        url, title = m.group(1), _clean(m.group(2))
        if 6 < len(title) < 60 and len(results) < page_size:
            results.append({"标题": title, "链接": url, "来源": "人民网"})
    if keyword:
        results = [r for r in results if keyword in r["标题"]][:page_size]
    return json.dumps({"人民网": results[:page_size]}, ensure_ascii=False, indent=2)

def fetch_gov_cn(keyword: str = "", page_size: int = 5) -> str:
    results = []
    html = _get("http://www.gov.cn/")
    for m in re.finditer(
        r'<a[^>]*href="(http[^"]*gov\.cn[^"]*)"[^>]*>(.*?)</a>',
        html, re.DOTALL
    ):
        url, title = m.group(1), _clean(m.group(2))
        if 6 < len(title) < 60 and len(results) < page_size:
            results.append({"标题": title, "链接": url, "来源": "国务院"})
    if keyword:
        results = [r for r in results if keyword in r["标题"]][:page_size]
    return json.dumps({"人民政府": results[:page_size]}, ensure_ascii=False, indent=2)

def fetch_people_data(keyword: str = "", page_size: int = 5) -> str:
    results = []
    html = _get("http://data.people.com.cn/")
    for m in re.finditer(
        r'<a[^>]*href="(http[^"]*data\.people[^"]*)"[^>]*>(.*?)</a>',
        html, re.DOTALL
    ):
        url, title = m.group(1), _clean(m.group(2))
        if 4 < len(title) < 80:
            results.append({"标题": title, "链接": url, "来源": "人民数据"})
    return json.dumps({"人民数据": results[:page_size]}, ensure_ascii=False, indent=2)

def fetch_zhihu(keyword: str, page_size: int = 5) -> str:
    results = []
    html = _get(f"https://www.zhihu.com/search?type=content&q={keyword}")
    if html:
        for m in re.finditer(
            r'<a[^>]*class="[^"]*ContentItem-title[^"]*"[^>]*href="([^"]*)"[^>]*>(.*?)</a>',
            html, re.DOTALL
        ):
            url, title = m.group(1), _clean(m.group(2))
            if 4 < len(title) < 100:
                results.append({"标题": title, "链接": "https://www.zhihu.com" + url, "来源": "知乎"})
    if not results:
        results.append({"提示": "知乎有反爬，直接爬虫可能取不到。关键词：" + keyword})
    return json.dumps({"知乎": results[:page_size]}, ensure_ascii=False, indent=2)

def fetch_news(keyword: str = "", page_size: int = 5) -> str:
    results = []
    q = keyword + " 新闻" if keyword else "今日头条"
    html = _get(f"https://www.baidu.com/s?wd={q}&rn={page_size}")
    for m in re.finditer(r'<div class="result[^"]*">(.*?)</div>', html, re.DOTALL):
        block = m.group(1)
        url_m = re.search(r'href="(http[^"]+)"', block)
        title_m = re.search(r'<a[^>]*>(.*?)</a>', block, re.DOTALL)
        if url_m and title_m:
            results.append({
                "标题": _clean(title_m.group(1))[:80],
                "链接": url_m.group(1),
                "来源": "百度新闻"
            })
    return json.dumps({"新闻": results[:page_size]}, ensure_ascii=False, indent=2)

def fetch_cnki(keyword: str = "", page_size: int = 5) -> str:
    return json.dumps({
        "知网": [{
            "提示": "知网反爬严格，建议通过官方入口检索",
            "官方入口": "https://www.cnki.net/",
            "搜索关键词": keyword,
        }]
    }, ensure_ascii=False, indent=2)

def fetch_gdepc(keyword: str = "", page_size: int = 5) -> str:
    results = []
    html = _get("https://www.gdepc.edu.cn/")
    for m in re.finditer(
        r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
        html, re.DOTALL
    ):
        url, title = m.group(1), _clean(m.group(2))
        if 4 < len(title) < 60:
            full_url = url if url.startswith("http") else f"https://www.gdepc.edu.cn{url}"
            if keyword and keyword not in title:
                continue
            results.append({"标题": title, "链接": full_url, "来源": "广环院官网"})
    return json.dumps({"广东环境保护工程职业学院": results[:page_size]}, ensure_ascii=False, indent=2)

SITE_TOOLS = {
    "人民网":       fetch_people_daily,
    "人民政府":     fetch_gov_cn,
    "人民数据":     fetch_people_data,
    "知乎":         fetch_zhihu,
    "新闻":         fetch_news,
    "知网":         fetch_cnki,
    "广东环境保护工程职业学院": fetch_gdepc,
}

def search_site(site_name: str, keyword: str = "", page_size: int = 5) -> str:
    if site_name not in ALLOWED_SITES:
        return json.dumps({
            "error": f"站点 '{site_name}' 不在允许列表中",
            "允许的站点": list(ALLOWED_SITES.keys())
        }, ensure_ascii=False)
    func = SITE_TOOLS.get(site_name)
    if not func:
        return json.dumps({"error": f"站点 '{site_name}' 的抓取函数未实现"}, ensure_ascii=False)
    return func(keyword=keyword, page_size=page_size)

def get_tools_for_llm() -> list[dict]:
    return [{
        "type": "function",
        "function": {
            "name": "search_site",
            "description": "从指定新闻/官方网站检索信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "site_name": {
                        "type": "string",
                        "enum": list(ALLOWED_SITES.keys()),
                        "description": "要检索的网站名称"
                    },
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "page_size": {"type": "integer", "description": "返回条数 1-10", "default": 5}
                },
                "required": ["site_name"]
            }
        }
    }]

if __name__ == "__main__":
    print("=== web_search 自测 ===")
    print(search_site("人民网", "党史"))