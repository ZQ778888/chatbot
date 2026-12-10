"""Agent 模块离线测试：模型客户端与搜索函数全部 mock，不发起真实网络请求。

覆盖：
1. 工具调用循环：模型返回 tool_calls → 执行搜索 → 收集 steps / 去重 sources；
2. 模型不可用时降级：不抛异常，返回兜底回复；
3. 来源按链接去重；
4. ``POST /agent`` 接口：写库与返回结构；空消息返回 400。
"""

from types import SimpleNamespace

from fastapi.testclient import TestClient

from app import storage
from app.main import app
from app.routers import agent


def _tool_call(call_id: str, name: str, arguments: str):
    fn = SimpleNamespace(name=name, arguments=arguments)
    return SimpleNamespace(id=call_id, function=fn)


def _message(content, tool_calls=None):
    return SimpleNamespace(role="assistant", content=content, tool_calls=tool_calls)


def _response(message):
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class _FakeClient:
    """按队列依次返回预设响应；可配置在调用时抛异常。"""

    def __init__(self, responses, raise_on_call: bool = False):
        self.responses = responses
        self.raise_on_call = raise_on_call
        self.calls = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self._create)
        )

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.raise_on_call:
            raise RuntimeError("boom")
        return self.responses.pop(0)


def test_tool_call_collects_steps_and_sources():
    tool_call = _tool_call("c1", "search_web", '{"query": "DeepSeek", "count": 3}')
    client = _FakeClient(
        [
            _response(_message(None, [tool_call])),
            _response(_message("这是最终答案", None)),
        ]
    )

    def fake_search(query, count=3):
        return {
            "query": query,
            "results": [
                {"title": "A", "url": "https://a.example", "snippet": "sa"},
                {"title": "B", "url": "https://b.example", "snippet": "sb"},
            ],
        }

    result = agent.run_agent("DeepSeek 是什么", [], client=client, search_fn=fake_search)

    assert result["reply"] == "这是最终答案"
    assert len(result["steps"]) == 1
    assert result["steps"][0]["tool"] == "search_web"
    assert result["steps"][0]["results"] == 2
    assert [s["url"] for s in result["sources"]] == [
        "https://a.example",
        "https://b.example",
    ]
    # 第二轮请求必须带上 tool 角色的搜索结果消息
    second_messages = client.calls[1]["messages"]
    assert any(m["role"] == "tool" for m in second_messages)


def test_degrades_when_model_fails():
    client = _FakeClient([], raise_on_call=True)

    def fake_search(query, count=3):
        return {"results": []}

    result = agent.run_agent("你好", [], client=client, search_fn=fake_search)

    assert "模型调用失败" in result["reply"]
    assert result["steps"] == []
    assert result["sources"] == []


def test_sources_deduplicated():
    tool_call = _tool_call("c1", "search_web", '{"query": "x"}')
    client = _FakeClient(
        [
            _response(_message(None, [tool_call])),
            _response(_message("结束", None)),
        ]
    )

    def fake_search(query, count=3):
        return {
            "results": [
                {"title": "重复", "url": "https://dup.example"},
                {"title": "重复", "url": "https://dup.example"},
            ]
        }

    result = agent.run_agent("x", [], client=client, search_fn=fake_search)
    assert len(result["sources"]) == 1


def test_agent_endpoint_persists(temp_db, monkeypatch):
    monkeypatch.setattr(
        agent,
        "run_agent",
        lambda question, history=None, **kw: {
            "reply": "Agent 回复",
            "steps": [{"tool": "search_web"}],
            "sources": [{"title": "T", "url": "https://t.example"}],
        },
    )

    client = TestClient(app)
    res = client.post(
        "/agent",
        json={"session_id": "agent-s1", "message": "介绍一下 DeepSeek"},
    )

    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == "Agent 回复"
    assert body["steps"][0]["tool"] == "search_web"
    assert body["sources"][0]["url"] == "https://t.example"

    history = storage.get_history("agent-s1")
    assert [m["role"] for m in history] == ["user", "assistant"]
    assert history[0]["content"] == "介绍一下 DeepSeek"
    assert history[1]["content"] == "Agent 回复"


def test_agent_endpoint_empty_message(temp_db):
    client = TestClient(app)
    res = client.post("/agent", json={"session_id": "s", "message": "  "})
    assert res.status_code == 400
