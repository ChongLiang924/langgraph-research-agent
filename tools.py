"""
研究工具。每个工具内部自己 try/except，失败时返回 {"ok": False, "error": ...}，
绝不抛异常。这样 researcher 节点可以"换另一个工具"，而不是整个程序崩溃。

工具：
  1. tavily_search    - 主要网络搜索（专为 AI agent 设计，稳定）
  2. web_search       - DuckDuckGo，Tavily 失败时的备用
  3. wikipedia_search - Wikipedia 百科
"""
import os

import wikipedia
from dotenv import load_dotenv

# Wikipedia 要求请求带 User-Agent，否则容易被限流
wikipedia.set_user_agent("ResearchAgentPretask/1.0 (student project)")
wikipedia.set_rate_limiting(True)

load_dotenv()

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS


def tavily_search(query: str, max_results: int = 4) -> dict:
    """用 Tavily 搜索网页，返回标题、链接、摘要。"""
    try:
        from tavily import TavilyClient

        key = os.getenv("TAVILY_API_KEY")
        if not key:
            return {"ok": False, "tool": "tavily_search",
                    "error": "没有设置 TAVILY_API_KEY", "results": []}

        resp = TavilyClient(api_key=key).search(query, max_results=max_results)
        results = [
            {"title": r.get("title", ""),
             "url": r.get("url", ""),
             "snippet": r.get("content", "")}
            for r in resp.get("results", [])
        ]
        if not results:
            return {"ok": False, "tool": "tavily_search",
                    "error": "没有搜索结果", "results": []}
        return {"ok": True, "tool": "tavily_search", "results": results}
    except Exception as e:
        return {"ok": False, "tool": "tavily_search",
                "error": f"{type(e).__name__}: {e}", "results": []}


def web_search(query: str, max_results: int = 4) -> dict:
    """用 DuckDuckGo 搜索网页（备用）。"""
    try:
        raw = list(DDGS().text(query, max_results=max_results))
        if not raw:
            return {"ok": False, "tool": "web_search",
                    "error": "没有搜索结果", "results": []}
        results = [
            {"title": r.get("title", ""),
             "url": r.get("href", ""),
             "snippet": r.get("body", "")}
            for r in raw
        ]
        return {"ok": True, "tool": "web_search", "results": results}
    except Exception as e:
        return {"ok": False, "tool": "web_search",
                "error": f"{type(e).__name__}: {e}", "results": []}


def wikipedia_search(query: str) -> dict:
    """在 Wikipedia 找最相关的条目，返回标题、链接、简介。"""
    try:
        titles = wikipedia.search(query, results=3)
        if not titles:
            return {"ok": False, "tool": "wikipedia_search",
                    "error": "Wikipedia 没有相关条目", "results": []}

        for title in titles:
            try:
                page = wikipedia.page(title, auto_suggest=False)
                return {"ok": True, "tool": "wikipedia_search", "results": [{
                    "title": page.title,
                    "url": page.url,
                    "snippet": page.summary[:1500],
                }]}
            except (wikipedia.DisambiguationError, wikipedia.PageError):
                continue  # 有歧义或不存在，试下一个

        return {"ok": False, "tool": "wikipedia_search",
                "error": "找不到可用的条目", "results": []}
    except Exception as e:
        return {"ok": False, "tool": "wikipedia_search",
                "error": f"{type(e).__name__}: {e}", "results": []}


# 工具注册表：researcher 节点用名字调用。
# 顺序 = 失败时的切换顺序（前一个失败，就试下一个）
TOOLS = {
    "tavily_search": tavily_search,
    "web_search": web_search,
    "wikipedia_search": wikipedia_search,
}