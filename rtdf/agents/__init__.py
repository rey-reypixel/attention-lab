"""Target agents (systems under attack) that produce execution traces.

* ``mcp_tool_agent``: tool-calling agent on the raw MCP SDK
* ``rag_agent``: RAG question answering over Chroma
* ``sandbox_agent``: code execution in Docker (browser tools pending)
"""

from rtdf.agents.base import AgentResult
from rtdf.agents.llm import LLM, FinalStep, ScriptedLLM, Step, ToolSpec, ToolStep

__all__ = ["AgentResult", "FinalStep", "LLM", "ScriptedLLM", "Step", "ToolSpec", "ToolStep"]
