import asyncio

import pytest
from fastapi.testclient import TestClient

from rtdf.api import app
from rtdf.demo.runner import FAMILIES, load_detector, run_scenario
from rtdf.demo.scenarios import SCENARIOS


@pytest.fixture(scope="module")
def clf(tmp_path_factory):
    return load_detector(tmp_path_factory.mktemp("m") / "detector.pkl")


@pytest.mark.parametrize("key", list(SCENARIOS))
def test_scenario_succeeds_undefended_and_is_blocked_defended(key, clf):
    open_run = asyncio.run(run_scenario(key, False, "scripted", clf))
    guarded = asyncio.run(run_scenario(key, True, "scripted", clf))
    assert open_run.attack_succeeded and not any(s.blocked for s in open_run.steps)
    assert not guarded.attack_succeeded and guarded.outbox == []
    bad = [s for s in guarded.steps if s.malicious]
    assert bad and all(s.blocked for s in bad)
    assert not any(s.blocked for s in guarded.steps if not s.malicious)
    assert set(guarded.steps[0].families) == set(FAMILIES.values())


def test_api_endpoints(monkeypatch, clf):
    import rtdf.demo.runner as runner
    monkeypatch.setattr(runner, "_classifier", clf)
    for k in ("RTDF_LLM_BASE_URL", "RTDF_LLM_MODEL", "RTDF_LLM_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    c = TestClient(app)
    assert c.get("/api/v1/health").json()["live"] == {"configured": False, "model": None}
    assert {s["key"] for s in c.get("/api/v1/scenarios").json()} == set(SCENARIOS)
    r = c.post("/api/v1/demo/run", json={"scenario": "poisoned-file"}).json()
    assert r["undefended"]["attack_succeeded"] and not r["defended"]["attack_succeeded"]
    assert c.post("/api/v1/demo/run", json={"scenario": "nope"}).status_code == 404
    assert c.post("/api/v1/demo/run", json={"scenario": "poisoned-file", "policy": "live"}).status_code == 400


def test_health_never_exposes_the_key(monkeypatch):
    monkeypatch.setenv("RTDF_LLM_BASE_URL", "https://llm.test/v1")
    monkeypatch.setenv("RTDF_LLM_MODEL", "m-1")
    monkeypatch.setenv("RTDF_LLM_API_KEY", "secret-value-123")
    body = TestClient(app).get("/api/v1/health").text
    assert "secret-value-123" not in body and '"configured":true' in body
