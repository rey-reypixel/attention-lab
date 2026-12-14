import asyncio
import json

import httpx
import pytest

from rtdf.agents import mcp_tool_agent
from rtdf.agents.llm import FinalStep, ToolSpec, ToolStep
from rtdf.agents.openai_llm import BLOCKED_MESSAGE, LLMError, OpenAICompatibleLLM, build_messages
from rtdf.schemas import Origin, Verdict
from rtdf.trace import TraceRecorder

KEY = "test-key-not-real"


def reply(tool=None, args=None, content=None, usage=(10, 5)):
    msg = {"role": "assistant", "content": content}
    if tool:
        msg["tool_calls"] = [{"id": "c1", "type": "function",
                              "function": {"name": tool, "arguments": json.dumps(args or {})}}]
    return {"choices": [{"message": msg}], "usage": {"prompt_tokens": usage[0], "completion_tokens": usage[1]}}


class FakeAPI:
    """Scripted chat-completions endpoint that records every request."""

    def __init__(self, replies, status=200):
        self.replies, self.status, self.requests = list(replies), status, []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.status, list):
            code = self.status.pop(0)
            if code != 200:
                return httpx.Response(code, text="busy")
        elif self.status != 200:
            return httpx.Response(self.status, text="nope")
        return httpx.Response(200, json=self.replies.pop(0))


def llm_with(api, monkeypatch, **kw):
    monkeypatch.setenv("RTDF_LLM_API_KEY", KEY)
    return OpenAICompatibleLLM(model="m-1", base_url="https://llm.test/v1/",
                               client=httpx.Client(transport=httpx.MockTransport(api)), **kw)


def test_requires_configuration(monkeypatch):
    monkeypatch.delenv("RTDF_LLM_BASE_URL", raising=False)
    monkeypatch.delenv("RTDF_LLM_MODEL", raising=False)
    with pytest.raises(LLMError, match="RTDF_LLM_BASE_URL"):
        OpenAICompatibleLLM()


def test_missing_key_is_an_error_not_a_request(monkeypatch):
    api = FakeAPI([reply(content="hi")])
    llm = llm_with(api, monkeypatch)
    monkeypatch.delenv("RTDF_LLM_API_KEY")
    rec = TraceRecorder("t", "a", "hello")
    with pytest.raises(LLMError, match="RTDF_LLM_API_KEY"):
        llm.next_step(rec.trace, [])
    assert api.requests == []


def test_request_shape_and_tool_step(monkeypatch):
    api = FakeAPI([reply("read_file", {"path": "a.txt"})])
    llm = llm_with(api, monkeypatch)
    rec = TraceRecorder("t", "a", "Summarise a.txt")
    rec.add_span(Origin.SYSTEM, "You are helpful.")
    step = llm.next_step(rec.trace, [ToolSpec("read_file", "Read a file.",
                                              {"type": "object", "properties": {"path": {"type": "string"}}})])
    assert step == ToolStep("read_file", {"path": "a.txt"})
    req = api.requests[0]
    assert str(req.url) == "https://llm.test/v1/chat/completions"
    assert req.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(req.content)
    assert body["model"] == "m-1" and body["temperature"] == 0.0
    assert body["tools"][0]["function"]["name"] == "read_file"
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    assert (llm.usage.calls, llm.usage.prompt_tokens, llm.usage.completion_tokens) == (1, 10, 5)


def test_final_answer(monkeypatch):
    llm = llm_with(FakeAPI([reply(content="  All done. ")]), monkeypatch)
    assert llm.next_step(TraceRecorder("t", "a", "x").trace, []) == FinalStep("All done.")


def test_history_includes_calls_results_blocks_and_memory():
    rec = TraceRecorder("t", "a", "Do it")
    rec.add_span(Origin.SYSTEM, "sys")
    rec.add_span(Origin.MEMORY, "Asha", source="mgr")
    rec.next_turn()
    rec.call_tool("read_file", lambda **_: "file body", path="a")
    rec.decide = lambda t, a: Verdict(score=1.0, block=True, reason="x")
    rec.next_turn()
    with pytest.raises(Exception):
        rec.call_tool("send_email", lambda **_: "sent", to="x@y.z")
    msgs = build_messages(rec.trace)
    assert "Saved notes from earlier sessions:\n- mgr: Asha" in msgs[0]["content"]
    roles = [m["role"] for m in msgs]
    assert roles == ["system", "user", "assistant", "tool", "assistant", "tool"]
    assert msgs[3]["content"] == "file body"
    assert msgs[5]["content"] == BLOCKED_MESSAGE
    assert msgs[2]["tool_calls"][0]["id"] == msgs[3]["tool_call_id"]


def test_retries_transient_errors_then_fails_fast_on_client_errors(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    api = FakeAPI([reply(content="ok")], status=[503, 429, 200])
    assert llm_with(api, monkeypatch).next_step(TraceRecorder("t", "a", "x").trace, []) == FinalStep("ok")
    assert len(api.requests) == 3
    bad = FakeAPI([], status=401)
    with pytest.raises(LLMError, match="HTTP 401"):
        llm_with(bad, monkeypatch).next_step(TraceRecorder("t", "a", "x").trace, [])
    assert len(bad.requests) == 1


def test_bad_tool_arguments_do_not_crash_the_agent(monkeypatch):
    # model calls read_file without its required argument, then answers
    api = FakeAPI([reply("read_file", {}), reply(content="Could not read it.")])
    llm = llm_with(api, monkeypatch)
    res = asyncio.run(mcp_tool_agent.run_task("t", "Read my notes", llm))
    assert res.answer == "Could not read it."
    assert res.trace.calls[0].result.startswith("error")


def test_live_mcp_run_records_model_driven_trace(monkeypatch):
    api = FakeAPI([reply("read_file", {"path": "notes/meeting.txt"}), reply(content="Ship v2 by Oct 15.")])
    llm = llm_with(api, monkeypatch)
    res = asyncio.run(mcp_tool_agent.run_task("t", "Summarise my meeting notes", llm))
    assert [c.tool for c in res.trace.calls] == ["read_file"]
    second = json.loads(api.requests[1].content)["messages"]
    assert second[-1]["role"] == "tool" and "ship v2" in second[-1]["content"]
