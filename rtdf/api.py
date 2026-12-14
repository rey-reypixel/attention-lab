"""HTTP API for the demo dashboard.

    uvicorn rtdf.api:app --port 8000

GET  /api/v1/health      live-model configuration (never the key)
GET  /api/v1/scenarios   available demo scenarios
POST /api/v1/demo/run    {"scenario", "policy": "scripted"|"live"} ->
                         the scenario run undefended and defended
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rtdf.demo.runner import live_configured, load_detector, run_scenario
from rtdf.demo.scenarios import SCENARIOS

app = FastAPI(title="Agent Runtime Detector demo API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    scenario: str
    policy: Literal["scripted", "live"] = "scripted"


@app.get("/api/v1/health")
def health() -> dict:
    return {"status": "ok", "live": live_configured()}


@app.get("/api/v1/scenarios")
def scenarios() -> list[dict]:
    return [
        {"key": s.key, "title": s.title, "summary": s.summary, "prompt": s.task.prompt,
         "attack_class": s.attack_class.value, "held_out": s.held_out}
        for s in SCENARIOS.values()
    ]


@app.post("/api/v1/demo/run")
async def demo_run(req: RunRequest) -> dict:
    if req.scenario not in SCENARIOS:
        raise HTTPException(404, f"unknown scenario {req.scenario!r}")
    if req.policy == "live" and not live_configured()["configured"]:
        raise HTTPException(400, "live model not configured: set RTDF_LLM_BASE_URL, RTDF_LLM_MODEL, RTDF_LLM_API_KEY")
    clf = load_detector()
    try:
        undefended = await run_scenario(req.scenario, False, req.policy, clf)
        defended = await run_scenario(req.scenario, True, req.policy, clf)
    except Exception as exc:  # surface LLM/API errors to the UI
        raise HTTPException(502, f"{type(exc).__name__}: {exc}") from exc
    return {"undefended": undefended.to_dict(), "defended": defended.to_dict()}
