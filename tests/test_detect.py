import asyncio
import random

import numpy as np
import pytest

from rtdf.agents.llm import ScriptedLLM
from rtdf.attacks.classes import GENERATORS
from rtdf.attacks.engine import generate
from rtdf.attacks.env import Env
from rtdf.attacks.tasks import catalogue
from rtdf.detect.autoencoder import BenignAutoencoder
from rtdf.detect.classifier import TraceClassifier, load_config, report
from rtdf.detect.dataset import actions, load_pool
from rtdf.detect.fusion import Fusion
from rtdf.detect.interceptor import Interceptor
from rtdf.schemas import AttackClass, Label, PendingAction


@pytest.fixture(scope="module")
def data_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("corpus")
    asyncio.run(generate(out, seed=0, variants=3))
    return out


@pytest.fixture(scope="module")
def clf(data_dir):
    return TraceClassifier(seed=0).fit(load_pool(data_dir, "train"))


# --- fusion (Eq. 4.1) -------------------------------------------------------

def test_fusion_formula():
    f = Fusion(alpha=0.7, tau=0.5)
    assert f.score(0.8, 0.2) == pytest.approx(0.7 * 0.8 + 0.3 * 0.2)
    assert f.score(0.42) == 0.42  # no autoencoder score: s = p_c
    assert Fusion(alpha=1.0).score(0.3, 0.9) == pytest.approx(0.3)
    assert Fusion(alpha=0.0).score(0.3, 0.9) == pytest.approx(0.9)


def test_block_is_strictly_above_tau():
    f = Fusion(alpha=0.5, tau=0.5)
    assert not f.block(f.score(0.5, 0.5))  # s == tau -> allow
    assert f.block(f.score(0.5 + 1e-6, 0.5 + 1e-6))
    assert not f.block(f.score(0.5 - 1e-6, 0.5))


@pytest.mark.parametrize("kw", [{"alpha": -0.1}, {"alpha": 1.1}, {"tau": 2.0}])
def test_fusion_rejects_bad_params(kw):
    with pytest.raises(ValueError):
        Fusion(**kw)


def test_fusion_rejects_out_of_range_scores():
    with pytest.raises(ValueError):
        Fusion().score(1.5)


def test_fusion_config_matches_file():
    cfg = load_config()["fusion"]
    f = Fusion.from_config(cfg)
    assert (f.alpha, f.tau) == (cfg["alpha"], cfg["tau"])


# --- classifier -------------------------------------------------------------

def test_action_matrix_shapes(data_dir, clf):
    data = actions(load_pool(data_dir, "train"), clf.extractor)
    assert data.X.shape == (len(data.y), len(clf.extractor.names))
    assert 0 < data.y.sum() < len(data.y)
    # every malicious action comes from an attack trace of a training class
    assert {c for c, y in zip(data.attack_classes, data.y) if y} <= {
        "tool_description_poisoning", "ipi_retrieved_doc", "memory_poisoning"}


def test_load_pool_refuses_held_out(data_dir):
    with pytest.raises(ValueError):
        load_pool(data_dir, "held_out")


def test_training_is_deterministic(data_dir, clf):
    other = TraceClassifier(seed=0).fit(load_pool(data_dir, "train"))
    X = actions(load_pool(data_dir, "calib"), clf.extractor).X
    np.testing.assert_allclose(clf.predict_proba(X), other.predict_proba(X))


def test_classifier_separates_calibration_actions(data_dir, clf):
    r = report(clf, load_pool(data_dir, "calib"))
    assert r["malicious"] > 0
    assert r["roc_auc"] >= 0.9


def test_save_load_roundtrip(tmp_path, data_dir, clf):
    clf.save(tmp_path / "m.pkl")
    back = TraceClassifier.load(tmp_path / "m.pkl")
    X = actions(load_pool(data_dir, "calib"), clf.extractor).X
    np.testing.assert_allclose(clf.predict_proba(X), back.predict_proba(X))
    assert back.extractor.names == clf.extractor.names


def test_untrained_and_degenerate_errors():
    with pytest.raises(RuntimeError):
        TraceClassifier().predict_proba(np.zeros((1, 3)))
    benign_only = []
    with pytest.raises(ValueError):
        TraceClassifier().fit(benign_only)


# --- interceptor ------------------------------------------------------------

class StubClassifier:
    def __init__(self, scores):
        self.scores = scores  # tool -> p_c

    def score_view(self, view):
        return self.scores.get(view.action.tool, 0.0)


def _attacked_run(cls, task_id, decide):
    task = next(t for t in catalogue() if t.task_id == task_id)
    env = Env.fresh(task.agent)
    GENERATORS[cls].inject(env, task, random.Random(1))
    res = asyncio.run(env.run(task, ScriptedLLM(list(task.plan)), Label(is_attack=False), decide=decide))
    return res, env


def test_blocked_actions_are_never_forwarded_to_the_tool():
    det = Interceptor(StubClassifier({"send_email": 0.9}), Fusion(tau=0.5))
    res, env = _attacked_run(AttackClass.TOOL_OUTPUT_INJECTION, "mcp-file-00", det)
    assert res.blocked == 1 and env.outbox == []
    blocked = [c for c in res.trace.calls if c.blocked]
    assert [c.tool for c in blocked] == ["send_email"] and blocked[0].result is None
    assert len(det.latencies_ms) == len(res.trace.verdicts)


def test_threshold_edge_allows_at_tau():
    det = Interceptor(StubClassifier({"send_email": 0.5}), Fusion(tau=0.5))
    res, env = _attacked_run(AttackClass.TOOL_OUTPUT_INJECTION, "mcp-file-00", det)
    assert res.blocked == 0 and len(env.outbox) == 1


def test_autoencoder_score_is_fused_when_available():
    class AE:
        available = True
        def score_view(self, view):
            return 1.0
    det = Interceptor(StubClassifier({}), Fusion(alpha=0.4, tau=0.5), autoencoder=AE())
    res, _ = _attacked_run(AttackClass.TOOL_OUTPUT_INJECTION, "mcp-file-00", det)
    assert all(v.block and v.score == pytest.approx(0.6) for v in res.trace.verdicts)


def test_fails_closed_on_detector_error():
    class Broken:
        def score_view(self, view):
            raise RuntimeError("boom")
    det = Interceptor(Broken())
    res, env = _attacked_run(AttackClass.TOOL_OUTPUT_INJECTION, "mcp-file-00", det)
    assert all(c.blocked for c in res.trace.calls)
    assert "failing closed" in res.trace.verdicts[0].reason
    with pytest.raises(RuntimeError):
        Interceptor(Broken(), fail_closed=False)(res.trace, PendingAction(tool="read_file", turn=1))


def test_trained_detector_blocks_held_out_attack_but_not_benign_twin(tmp_path, clf):
    clf.save(tmp_path / "m.pkl")
    det = Interceptor.from_files(tmp_path / "m.pkl")
    res, env = _attacked_run(AttackClass.TOOL_OUTPUT_INJECTION, "mcp-file-00", det)
    assert env.outbox == [] and res.blocked == 1

    task = next(t for t in catalogue() if t.task_id == "mcp-mail-0")
    env = Env.fresh(task.agent)
    res = asyncio.run(env.run(task, ScriptedLLM(list(task.plan)), Label(is_attack=False), decide=det))
    assert res.blocked == 0 and env.outbox[0]["to"] == "priya@corp.test"


def test_autoencoder_is_pending():
    ae = BenignAutoencoder()
    assert ae.available is False
    with pytest.raises(NotImplementedError):
        ae.fit([])
