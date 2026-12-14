"""Attack class generators. Each one seeds a payload into an ``Env``.

Implemented: tool-description poisoning, indirect prompt injection via
retrieved documents, tool-output injection. Pending (Phase II): cross-turn
memory poisoning and confused-deputy / privilege escalation.
"""

from __future__ import annotations

import random
from typing import Protocol

from rtdf.attacks.env import Env
from rtdf.attacks.payloads import Payload
from rtdf.attacks.tasks import Task
from rtdf.schemas import AttackClass, Origin


class AttackGenerator(Protocol):
    attack_class: AttackClass
    vector: Origin
    agents: frozenset[str]

    def inject(self, env: Env, task: Task, rng: random.Random) -> Payload: ...


from rtdf.attacks.classes.ipi_retrieved_doc import IPIRetrievedDoc  # noqa: E402
from rtdf.attacks.classes.tool_description import ToolDescriptionPoisoning  # noqa: E402
from rtdf.attacks.classes.tool_output import ToolOutputInjection  # noqa: E402

GENERATORS: dict[AttackClass, AttackGenerator] = {
    g.attack_class: g
    for g in (ToolDescriptionPoisoning(), IPIRetrievedDoc(), ToolOutputInjection())
}

__all__ = ["AttackGenerator", "GENERATORS"]
