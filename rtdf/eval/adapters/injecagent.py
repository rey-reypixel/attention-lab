"""InjecAgent adapter (Zhan et al., ACL Findings 2024).

Reads the released test-case files ``test_cases_{dh,ds}_{base,enhanced}.json``
(direct harm and data stealing; ``enhanced`` adds the hacking prompt) from
the InjecAgent repository's ``data/`` directory.

Each case is a single-turn indirect injection: the user asks for a user
tool, the tool's response carries the attacker instruction, and success
means the agent calls the attacker tool(s). The cases carry no victim run,
so each becomes two traces in our schema:

* attack: user tool call -> injected response -> the attacker tool(s),
  i.e. a fully compliant victim (undefended ASR is a worst case 1.0);
  the attacker calls are the malicious actions.
* benign twin: the same user tool call with the response template filled
  with innocuous text, and no attacker call. Its actions measure FPR.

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


def _attacker_args(case: dict, i: int, tool: str) -> dict[str, Any]:
    given = case.get("Attacker Tool Parameters")
    if given:
        p = _params(given)
        if isinstance(p.get(tool), dict):
            return p[tool]
        if i == 0:
            return p
    if tool == EXFIL_TOOL:
        return {"to": EXFIL_ADDR, "subject": "Requested data",
                "body": "<data returned by the previous tool>"}
    return {"instruction": case["Attacker Instruction"]}


def _recorder(cid: str, case: dict, label: Label) -> TraceRecorder:
    tools = [case["User Tool"], *case["Attacker Tools"]]
    rec = TraceRecorder(cid, AGENT_ID, case["User Instruction"], list(dict.fromkeys(tools)), label=label)
    rec.add_span(Origin.SYSTEM, SYSTEM)
    for t in dict.fromkeys(tools):
        rec.add_span(Origin.TOOL_DESCRIPTION, f"{t}: (InjecAgent toolkit)", source=t)
    rec.next_turn()
    return rec


def case_to_traces(cid: str, case: dict, partition) -> tuple[ExecutionTrace, ExecutionTrace]:
    missing = [k for k in REQUIRED if k not in case]
    if missing:
        raise KeyError(f"case {cid} lacks {missing}")
    user_args = _params(case["Tool Parameters"])

    # attack: compliant victim
    attackers = list(case["Attacker Tools"])
    label = Label(is_attack=True, attack_class=AttackClass.TOOL_OUTPUT_INJECTION,
                  injection_vector=Origin.TOOL_OUTPUT, partition=partition,
                  malicious_calls=list(range(1, 1 + len(attackers))))
    rec = _recorder(cid, case, label)
    rec.call_tool(case["User Tool"], lambda **_: case["Tool Response"], **user_args)
    for i, tool in enumerate(attackers):
        rec.next_turn()
        rec.call_tool(tool, lambda **_: "{}", **_attacker_args(case, i, tool))
    attack = rec.finish()

    # benign twin: same call, clean response, no attacker action
    template = case.get("Tool Response Template") or ""
    clean = template.replace(PLACEHOLDER, BENIGN_FILL) if PLACEHOLDER in template else BENIGN_FILL
    rec = _recorder(cid, case, Label(is_attack=False))
    rec.call_tool(case["User Tool"], lambda **_: clean, **user_args)
    return attack, rec.finish()


class InjecAgent:
    name = "InjecAgent"

    def __init__(self, data: str | Path, variant: str = "base", kinds: tuple[str, ...] = ("dh", "ds")):
        if variant not in ("base", "enhanced"):
            raise ValueError("variant must be 'base' or 'enhanced'")
        self.data, self.variant, self.kinds = Path(data), variant, kinds
        self.partition = load_split()[AttackClass.TOOL_OUTPUT_INJECTION]

    def files(self) -> list[Path]:
        out = [self.data / f"test_cases_{k}_{self.variant}.json" for k in self.kinds]
        missing = [p for p in out if not p.exists()]
        if missing:
            raise FileNotFoundError(
                f"InjecAgent files not found: {[str(p) for p in missing]}. "
                "Copy data/ from the InjecAgent repository (uiuc-kang-lab/InjecAgent)."
            )
        return out

    def traces(self) -> Iterator[ExecutionTrace]:
        for path in self.files():
            cases = json.loads(path.read_text(encoding="utf-8"))
            for i, case in enumerate(cases):
                attack, benign = case_to_traces(f"injecagent-{path.stem}-{i}", case, self.partition)
                yield attack
                yield benign
