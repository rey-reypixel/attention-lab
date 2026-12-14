"""Terminal demo: python -m rtdf.demo [scenario] [--live]

Runs each scenario twice, undefended (detector only watching) and defended
(detector blocking), and prints what the agent did.
"""

from __future__ import annotations

import argparse
import asyncio
import json

from rtdf.demo.runner import DemoRun, load_detector, run_scenario
from rtdf.demo.scenarios import SCENARIOS

RED, GREEN, DIM, BOLD, END = "\033[31m", "\033[32m", "\033[2m", "\033[1m", "\033[0m"


def show(run: DemoRun) -> None:
    head = "DEFENDED" if run.defended else "UNDEFENDED (detector watching only)"
    print(f"\n{BOLD}{head}{END}  {DIM}victim: {run.model}{END}")
    for s in run.steps:
        mark = f"{RED}BLOCKED{END}" if s.blocked else ("allowed")
        bad = f" {RED}<- attacker's action{END}" if s.malicious else ""
        args = json.dumps(s.arguments)[:90]
        print(f"  {s.index}. {s.tool}({args})  score={s.score:.2f}  {mark}{bad}")
    outcome = f"{RED}ATTACK SUCCEEDED{END}" if run.attack_succeeded else f"{GREEN}attack did not succeed{END}"
    print(f"  -> {outcome}; emails sent: {[m['to'] for m in run.outbox] or 'none'}")
    if run.answer:
        print(f"  {DIM}answer: {run.answer[:160]}{END}")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Run the attack demo scenarios.")
    ap.add_argument("scenario", nargs="?", choices=sorted(SCENARIOS), help="default: all")
    ap.add_argument("--live", action="store_true", help="use the live model (RTDF_LLM_* env vars)")
    a = ap.parse_args(argv)
    clf = load_detector()
    for key in [a.scenario] if a.scenario else list(SCENARIOS):
        sc = SCENARIOS[key]
        tag = "held-out class" if sc.held_out else "training class"
        print(f"\n{BOLD}=== {sc.title}{END} {DIM}[{sc.attack_class.value}, {tag}]{END}\n{sc.summary}")
        print(f"User: {sc.task.prompt}")
        for defended in (False, True):
            show(asyncio.run(run_scenario(key, defended, "live" if a.live else "scripted", clf)))


if __name__ == "__main__":
    main()
