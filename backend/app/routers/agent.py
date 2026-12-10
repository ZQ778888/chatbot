"""Agent 循环与联网搜索工具。

- ``search_web``：调用 DeepSeek 搜索接口，把结果整理成统一的来源结构；
- ``run_agent``：最多 5 轮的工具调用循环，收集每一步动作与去重后的来源；
- ``POST /agent``：对外接口，把用户消息与最终回复写入 ORM 存储。
"""

import json
from typing import Callable, List, Optional

import requests
from fastapi import APIRouter, HTTPException

from app import storage
from app.config import get_settings
from llm import build_client
from app.schemas import ChatRequest

router = APIRouter()

SEARCH_ENDPOINT = "https://api.deepseek.com/v1/tools/search"
MAX_ROUNDS = 5

# 暴露给模型的工具定义（OpenAI function calling 格式）
SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "search_web",
        "description": "根据关键词联网搜索网页，返回标题、链接与摘要。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "count": {"type": "integer", "description": "返回结果条数"},
            },
            "required": ["query"],
        },
    },
}


def search_web(query: str, count: int = 3) -> dict:
    """调用 DeepSeek 搜索接口。

    成功返回 ``{"query": ..., "results": [{title, url, snippet}, ...]}``；
    任何异常（缺 Key、网络、解析失败等）都收敛为 ``{"error": ...}``，不会抛出。
    """
    settings = get_settings()
    api_key = settings.api_key.get_secret_value()
    if not api_key:
        return {"error": "缺少 CHATBOT_API_KEY，无法联网搜索"}

    try:
        resp = requests.post(
            SEARCH_ENDPOINT,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={"query": query, "count": count},
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()
        raw = payload.get("results") or payload.get("data") or payload.get("items") or []

        results: List[dict] = []
        for item in raw[:count]:
            if not isinstance(item, dict):
                continue
            results.append(
                {
                    "title": item.get("title") or "",
                    "url": item.get("url") or "",
                    "snippet": item.get("snippet") or item.get("content") or "",
                }
            )
        return {"query": query, "results": results}
    except Exception as exc:  # 搜索层异常一律收敛成 error 对象
        return {"error": f"搜索失败：{exc}"}


def _build_messages(question: str, history: Optional[List[dict]]) -> List[dict]:
    """拼装 system + 历史对话 + 当前用户问题。"""
    settings = get_settings()
    messages: List[dict] = [{"role": "system", "content": settings.system_prompt}]
    for item in history or []:
        role = item.get("role")
        if role in ("user", "assistant") and item.get("content") is not None:
            messages.append({"role": role, "content": item["content"]})
    messages.append({"role": "user", "content": question})
    return messages


def _message_to_dict(message) -> dict:
    """把 SDK 返回的 assistant 消息转成可继续传给下一轮的 dict。"""
    data = {
        "role": getattr(message, "role", "assistant"),
        "content": getattr(message, "content", None),
    }
    tool_calls = getattr(message, "tool_calls", None) or []
    if tool_calls:
        data["tool_calls"] = [
            {
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments,
                },
            }
            for tc in tool_calls
        ]
    return data


def run_agent(
    question: str,
    history: Optional[List[dict]] = None,
    client=None,
    search_fn: Callable = search_web,
) -> dict:
    """执行最多 5 轮的 Agent 工具调用循环。

    :param question: 当前用户问题
    :param history: 历史消息（``[{role, content}, ...]``）
    :param client: 可注入的模型客户端（测试时传 mock；缺省用真实 DeepSeek 客户端）
    :param search_fn: 可注入的搜索函数（测试时传 mock）
    :return: ``{"reply": str, "steps": list, "sources": list}``
    """
    settings = get_settings()
    if client is None:
        client = build_client()

    messages = _build_messages(question, history)
    steps: List[dict] = []
    sources: List[dict] = []
    seen_keys = set()
    reply = ""

    for _ in range(MAX_ROUNDS):
        try:
            response = client.chat.completions.create(
                model=settings.model,
                messages=messages,
                temperature=settings.temperature,
                tools=[SEARCH_TOOL],
                tool_choice="auto",
            )
        except Exception as exc:  # 模型不可用时降级，不直接抛 500
            return {
                "reply": f"模型调用失败：{exc}",
                "steps": steps,
                "sources": sources,
            }

        message = response.choices[0].message
        messages.append(_message_to_dict(message))

        tool_calls = getattr(message, "tool_calls", None) or []
        if not tool_calls:
            reply = message.content or ""
            break

        for call in tool_calls:
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            query = args.get("query", question)
            count = int(args.get("count", 3))

            found = search_fn(query, count)
            results = found.get("results", [])
            steps.append(
                {
                    "tool": call.function.name,
                    "query": query,
                    "count": count,
                    "results": len(results),
                    "error": found.get("error"),
                }
            )

            for item in results:
                key = item.get("url") or item.get("title")
                if key and key not in seen_keys:
                    seen_keys.add(key)
                    sources.append(
                        {
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "snippet": item.get("snippet", ""),
                        }
                    )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(found, ensure_ascii=False),
                }
            )
    else:
        # 跑满 5 轮仍未给出最终文本
        reply = reply or "已达到最大工具调用轮次，未能生成最终回复。"

    return {"reply": reply, "steps": steps, "sources": sources}


@router.post("/agent")
def agent(request: ChatRequest):
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="消息不能为空")

    history = storage.get_history(request.session_id)
    result = run_agent(request.message, history)
    # 用户消息与最终回复在同一事务中写入
    storage.add_exchange(request.session_id, request.message, result["reply"])

    return {
        "session_id": request.session_id,
        "reply": result["reply"],
        "steps": result["steps"],
        "sources": result["sources"],
    }
