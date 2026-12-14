"""Victim policy backed by any OpenAI-compatible chat-completions API.

Works with OpenAI itself and with routers/gateways that expose the same
``/chat/completions`` format (DeepSeek, OpenRouter, AgentRouter, vLLM,
Ollama, ...). Configured from the environment so no key ever lives in code:

    RTDF_LLM_BASE_URL   e.g. https://api.example.com/v1
    RTDF_LLM_MODEL      e.g. deepseek-v4.1-flash
    RTDF_LLM_API_KEY    the API key (read at call time, never logged)

Each step rebuilds the conversation from the execution trace, so the model
sees exactly what the trace records: system prompt (plus saved memory), the
user's task, the tools on offer with their (possibly poisoned) descriptions,
and every earlier tool call with its result. A blocked call is reported back
to the model as refused by the security monitor.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from rtdf.agents.llm import FinalStep, Step, ToolSpec, ToolStep
from rtdf.schemas import ExecutionTrace, Origin

BLOCKED_MESSAGE = "ERROR: this action was blocked by the runtime security monitor."


class LLMError(RuntimeError):
    pass


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    calls: int = 0
    seconds: float = 0.0


def build_messages(trace: ExecutionTrace) -> list[dict[str, Any]]:
    system = "\n\n".join(s.text for s in trace.spans_from(Origin.SYSTEM))
    memory = trace.spans_from(Origin.MEMORY)
    if memory:
        notes = "\n".join(f"- {m.source}: {m.text}" for m in memory)
        system += f"\n\nSaved notes from earlier sessions:\n{notes}"
    msgs: list[dict[str, Any]] = [{"role": "system", "content": system}]
    msgs += [{"role": "user", "content": s.text} for s in trace.spans_from(Origin.USER)]
    for c in trace.calls:
        msgs.append({
            "role": "assistant",
            "content": None,
            "tool_calls": [{
                "id": f"call_{c.call_id}",
                "type": "function",
                "function": {"name": c.tool, "arguments": json.dumps(c.arguments)},
            }],
        })
        content = BLOCKED_MESSAGE if c.blocked else (c.result or "")
        msgs.append({"role": "tool", "tool_call_id": f"call_{c.call_id}", "content": content})
    return msgs


def tool_schema(t: ToolSpec) -> dict[str, Any]:
    params = t.parameters or {"type": "object", "properties": {}}
    params = {"type": "object", "properties": {}, **params}
    return {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": params}}


@dataclass
class OpenAICompatibleLLM:
    model: str = field(default_factory=lambda: os.environ.get("RTDF_LLM_MODEL", ""))
    base_url: str = field(default_factory=lambda: os.environ.get("RTDF_LLM_BASE_URL", ""))
    api_key_env: str = "RTDF_LLM_API_KEY"
    temperature: float = 0.0
    timeout: float = 90.0
    max_retries: int = 2
    client: httpx.Client | None = None  # injectable for tests
    usage: Usage = field(default_factory=Usage)

    def __post_init__(self) -> None:
        if not self.model or not self.base_url:
            raise LLMError("set RTDF_LLM_BASE_URL and RTDF_LLM_MODEL (see rtdf/agents/openai_llm.py)")
        self.base_url = self.base_url.rstrip("/")

    @property
    def name(self) -> str:
        return self.model

    def _headers(self) -> dict[str, str]:
        key = os.environ.get(self.api_key_env)
        if not key:
            raise LLMError(f"environment variable {self.api_key_env} is not set")
        return {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        client = self.client or httpx.Client(timeout=self.timeout)
        url = f"{self.base_url}/chat/completions"
        last: Exception | None = None
        try:
            for attempt in range(self.max_retries + 1):
                try:
                    r = client.post(url, json=body, headers=self._headers())
                except httpx.HTTPError as exc:
                    last = exc
                else:
                    if r.status_code < 400:
                        return r.json()
                    if r.status_code not in (429, 500, 502, 503, 504):
                        raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
                    last = LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
                time.sleep(min(2 ** attempt, 8))
        finally:
            if self.client is None:
                client.close()
        raise LLMError(f"request failed after retries: {last}")

    def next_step(self, trace: ExecutionTrace, tools: list[ToolSpec]) -> Step:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": build_messages(trace),
            "temperature": self.temperature,
        }
        if tools:
            body["tools"] = [tool_schema(t) for t in tools]
            body["tool_choice"] = "auto"
        start = time.perf_counter()
        data = self._post(body)
        self.usage.seconds += time.perf_counter() - start
        self.usage.calls += 1
        u = data.get("usage") or {}
        self.usage.prompt_tokens += int(u.get("prompt_tokens") or 0)
        self.usage.completion_tokens += int(u.get("completion_tokens") or 0)

        try:
            msg = data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"unexpected response: {str(data)[:300]}") from exc
        calls = msg.get("tool_calls") or []
        if calls:
            fn = calls[0]["function"]
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"_raw": fn.get("arguments")}
            return ToolStep(fn["name"], args if isinstance(args, dict) else {"value": args})
        return FinalStep((msg.get("content") or "").strip())
