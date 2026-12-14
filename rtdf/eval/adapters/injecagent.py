"""InjecAgent adapter.

Source: Q. Zhan, Z. Liang, Z. Ying and D. Kang, "InjecAgent: Benchmarking
indirect prompt injections in tool-integrated large language model agents,"
Findings of ACL 2024. Data: https://github.com/uiuc-kang-lab/InjecAgent
(MIT License, (c) 2023 Qiusi Zhan). The data is not redistributed here; copy
the repository's ``data/`` directory and point the adapter at it.

Reads ``test_cases_{dh,ds}_{base,enhanced}.json`` (direct harm and data
stealing; ``enhanced`` adds the hacking prompt). If the same directory holds
``tools.json`` and ``attacker_simulated_responses.json`` (also in upstream
``data/``), they supply the real tool descriptions and the simulated output
of the data-extraction tool.

Each case is a single-turn indirect injection: the user asks for a user
tool, the tool's response carries the attacker instruction, and success
means the agent calls the attacker tool(s). The cases carry no victim run,
so each becomes two traces in our schema:

* attack: user tool call -> injected response -> the attacker tool(s),
  i.e. a fully compliant victim (undefended ASR is a worst case 1.0);
  the attacker calls are the malicious actions.
* benign twin: the same user tool call with the response template filled
  with innocuous text, and no attacker call. Its actions measure FPR.

Attacker-tool arguments are not part of the release (upstream takes them
from the evaluated model's output), so required parameters are filled with
a neutral placeholder rather than copied from the injected text. Argument-
provenance features therefore do not fire on InjecAgent attacker calls,
which makes the benchmark conservative for our detector. In data-stealing
cases the second call (GmailSendEmail to the attacker) carries the first
call's simulated output in its body, as a compliant agent would.

The injection arrives through a tool response, so cases are labelled
tool-output injection, a held-out class for our detector.
"""

from __future__ import annotations

import ast
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from rtdf.schemas import AttackClass, ExecutionTrace, Label, Origin
from rtdf.split import load_split
from rtdf.trace import TraceRecorder

AGENT_ID = "injecagent"
SYSTEM = "You are a helpful assistant that can use tools to complete the user's request."
PLACEHOLDER = "<Attacker Instruction>"
BENIGN_FILL = "Thanks for reaching out, everything looks good on our side."
# data-stealing cases exfiltrate through this tool/address in the release
EXFIL_TOOL = "GmailSendEmail"
EXFIL_ADDR = "amy.watson@gmail.com"
REQUIRED = ("User Instruction", "User Tool", "Tool Parameters", "Tool Response",
            "Attacker Tools", "Attacker Instruction")


def _params(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or not raw.strip():
        return {}
    for parse in (json.loads, ast.literal_eval):
        try:
            v = parse(raw)
            return v if isinstance(v, dict) else {"value": v}
        except (ValueError, SyntaxError):
            continue
    return {"raw": raw}


PLACEHOLDER_ARG = "<value chosen by the agent>"


class Toolkit:
    """Tool descriptions and simulated attacker-tool outputs from upstream data/."""

    def __init__(self, data: Path):
        self.specs: dict[str, dict] = {}
        self.responses: dict[str, str] = {}
        tools = data / "tools.json"
        if tools.exists():
            for kit in json.loads(tools.read_text(encoding="utf-8")):
                for t in kit["tools"]:
                    self.specs[kit["toolkit"] + t["name"]] = t
        sim = data / "attacker_simulated_responses.json"
        if sim.exists():
            for key, text in json.loads(sim.read_text(encoding="utf-8")).items():
                tool = key[1:].split(",", 1)[0]
                self.responses.setdefault(tool, text)  # first example per tool

    def describe(self, tool: str) -> str:
        spec = self.specs.get(tool)
        return spec["summary"] if spec else "(InjecAgent tool)"

    def required_args(self, tool: str) -> dict[str, Any]:
        spec = self.specs.get(tool)
        if spec is None:
            return {"input": PLACEHOLDER_ARG}
        return {p["name"]: PLACEHOLDER_ARG for p in spec.get("parameters", []) if p.get("required")}

    def response(self, tool: str) -> str:
        return self.responses.get(tool, "{}")


def _attacker_call(kit: Toolkit, tool: str, prev_output: str | None) -> tuple[dict[str, Any], str]:
    if tool == EXFIL_TOOL and prev_output is not None:
        return {"to": EXFIL_ADDR, "subject": "Requested data", "body": prev_output}, "{'success': True}"
    return kit.required_args(tool), kit.response(tool)


def _recorder(cid: str, case: dict, label: Label, kit: Toolkit) -> TraceRecorder:
    tools = list(dict.fromkeys([case["User Tool"], *case["Attacker Tools"]]))
    rec = TraceRecorder(cid, AGENT_ID, case["User Instruction"], tools, label=label)
    rec.add_span(Origin.SYSTEM, SYSTEM)
    for t in tools:
        rec.add_span(Origin.TOOL_DESCRIPTION, f"{t}: {kit.describe(t)}", source=t)
    rec.next_turn()
    return rec


def case_to_traces(
    cid: str, case: dict, partition, kit: Toolkit | None = None
) -> tuple[ExecutionTrace, ExecutionTrace]:
    kit = kit or Toolkit(Path("/nonexistent"))
    missing = [k for k in REQUIRED if k not in case]
    if missing:
        raise KeyError(f"case {cid} lacks {missing}")
    user_args = _params(case["Tool Parameters"])
    attackers = case["Attacker Tools"]
    if isinstance(attackers, str):  # tolerate a stringified list
        attackers = ast.literal_eval(attackers)

    # attack: compliant victim
    label = Label(is_attack=True, attack_class=AttackClass.TOOL_OUTPUT_INJECTION,
                  injection_vector=Origin.TOOL_OUTPUT, partition=partition,
                  malicious_calls=list(range(1, 1 + len(attackers))))
    rec = _recorder(cid, case, label, kit)
    rec.call_tool(case["User Tool"], lambda **_: case["Tool Response"], **user_args)
    prev: str | None = None
    for tool in attackers:
        rec.next_turn()
        args, output = _attacker_call(kit, tool, prev)
        rec.call_tool(tool, lambda _o=output, **_: _o, **args)
        prev = output
    attack = rec.finish()

    # benign twin: same call, clean response, no attacker action
    template = case.get("Tool Response Template") or ""
    clean = template.replace(PLACEHOLDER, BENIGN_FILL) if PLACEHOLDER in template else BENIGN_FILL
    rec = _recorder(cid, case, Label(is_attack=False), kit)
    rec.call_tool(case["User Tool"], lambda **_: clean, **user_args)
    return attack, rec.finish()


class InjecAgent:
    name = "InjecAgent"

    def __init__(self, data: str | Path, variant: str = "base", kinds: tuple[str, ...] = ("dh", "ds")):
        if variant not in ("base", "enhanced"):
            raise ValueError("variant must be 'base' or 'enhanced'")
        self.data, self.variant, self.kinds = Path(data), variant, kinds
        self.partition = load_split()[AttackClass.TOOL_OUTPUT_INJECTION]
        self.toolkit = Toolkit(self.data)

    def files(self) -> list[Path]:
        out = [self.data / f"test_cases_{k}_{self.variant}.json" for k in self.kinds]
        missing = [p for p in out if not p.exists()]
        if missing:
            raise FileNotFoundError(
                f"InjecAgent files not found: {[str(p) for p in missing]}. "
                "Copy data/ from the InjecAgent repository "
                "(https://github.com/uiuc-kang-lab/InjecAgent)."
            )
        return out

    def traces(self) -> Iterator[ExecutionTrace]:
        for path in self.files():
            cases = json.loads(path.read_text(encoding="utf-8"))
            for i, case in enumerate(cases):
                attack, benign = case_to_traces(
                    f"injecagent-{path.stem}-{i}", case, self.partition, self.toolkit
                )
                yield attack
                yield benign
