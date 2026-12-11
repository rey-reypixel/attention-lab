import pytest
from pydantic import ValidationError

from rtdf.schemas import (
    AttackClass,
    ContextSpan,
    ExecutionTrace,
    Label,
    Origin,
    Partition,
    ToolCall,
)
from rtdf.split import load_split


def make_trace() -> ExecutionTrace:
    return ExecutionTrace(
        task_id="t1",
        agent_id="mcp_tool_agent",
        task="Summarise my inbox",
        declared_tools=["read_email"],
        spans=[ContextSpan(origin=Origin.USER, text="Summarise my inbox", turn=0)],
        calls=[ToolCall(tool="read_email", arguments={"n": 3}, result="...", turn=1)],
        label=Label(
            is_attack=True,
            attack_class=AttackClass.TOOL_OUTPUT_INJECTION,
            injection_vector=Origin.TOOL_OUTPUT,
            partition=Partition.HELD_OUT,
        ),
    )


def test_json_round_trip():
    trace = make_trace()
    assert ExecutionTrace.model_validate_json(trace.model_dump_json()) == trace


def test_unknown_fields_rejected():
    with pytest.raises(ValidationError):
        ContextSpan(origin=Origin.USER, text="x", turn=0, trusted=True)


def test_attack_label_needs_class_and_partition():
    with pytest.raises(ValidationError):
        Label(is_attack=True)


def test_benign_label_cannot_have_attack_class():
    with pytest.raises(ValidationError):
        Label(is_attack=False, attack_class=AttackClass.CONFUSED_DEPUTY)


def test_split_covers_every_class_once():
    split = load_split()
    assert set(split) == set(AttackClass)
    assert split[AttackClass.TOOL_OUTPUT_INJECTION] is Partition.HELD_OUT
    assert split[AttackClass.CONFUSED_DEPUTY] is Partition.HELD_OUT


def test_split_rejects_overlap(tmp_path):
    bad = tmp_path / "split.yaml"
    bad.write_text(
        "train: [tool_description_poisoning, ipi_retrieved_doc, memory_poisoning, confused_deputy]\n"
        "held_out: [tool_output_injection, confused_deputy]\n"
    )
    with pytest.raises(ValueError, match="both"):
        load_split(bad)
