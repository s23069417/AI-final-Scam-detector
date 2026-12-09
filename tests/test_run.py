"""Tests for the evaluation runner. No real API: the agent gets the fake client."""

import json

import anthropic
import httpx2
import pytest

from eval import run
from eval.dataset import Message, write_messages
from eval.run import agent_system, main, run_messages
from scam_detector.agent import ScamAgent
from tests.fakes import FakeClient, response, tool_use, verdict

SCAM = "Срочно продиктуйте код из СМС, иначе карта будет заблокирована."
LEGIT = "Ертең сабақ сағат 9-да басталады."


def messages():
    return [
        Message("kk-001", "kk", "scam", "fake_bank", SCAM, "own", "U"),
        Message("kk-002", "kk", "legitimate", "personal", LEGIT, "own", "U"),
    ]


def fake_agent(*script):
    return ScamAgent(client=FakeClient(*script), model="test-model", effort="low")


def test_run_messages_with_a_simple_system():
    results = run_messages(messages(), lambda text: {"label": "scam"})
    assert [(r["id"], r["gold"], r["label"]) for r in results] == [
        ("kk-001", "scam", "scam"),
        ("kk-002", "legitimate", "scam"),
    ]
    assert all("text" not in r for r in results)  # results never hold message text
    assert all(r["seconds"] >= 0 for r in results)


def test_agent_system_records_grounding_and_cost():
    predict = agent_system(
        fake_agent(
            response(tool_use("detect_requests")),
            response(verdict("scam", ["code_request", "invented_id"], "Просят код.")),
        )
    )
    p = predict(SCAM)
    assert p["label"] == "scam"
    assert p["source"] == "agent"
    assert (p["grounded"], p["ungrounded"]) == (1, 1)
    assert p["llm_calls"] == 2
    assert p["input_tokens"] == 200  # the fake client reports 100 per call
    assert p["tools_called_by_llm"] == ["detect_requests"]
    assert "code_request" in p["signals"]
    assert p["model"] == "test-model"


def test_rules_fallback_does_not_count_as_grounded():
    outage = anthropic.APIConnectionError(
        request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    )
    p = agent_system(fake_agent(outage))(SCAM)
    assert p["source"] == "rules_fallback"
    assert p["label"] == "scam"  # the safety floor still works
    assert (p["grounded"], p["ungrounded"]) == (0, 0)


def test_rejected_message():
    p = agent_system(fake_agent())("   ")
    assert p["label"] == "rejected"


def test_configuration_errors_stop_the_run():
    bad_key = anthropic.AuthenticationError(
        "bad key",
        response=httpx2.Response(
            401, request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
        ),
        body=None,
    )
    predict = agent_system(fake_agent(bad_key))
    with pytest.raises(anthropic.AuthenticationError):
        run_messages(messages(), predict)


@pytest.fixture
def data_dir(tmp_path):
    write_messages(tmp_path / "dev" / "messages.csv", messages())
    write_messages(tmp_path / "test" / "messages.csv", messages())
    return tmp_path


@pytest.fixture
def always_scam(monkeypatch):
    monkeypatch.setitem(run.SYSTEMS, "agent", lambda: (lambda text: {"label": "scam"}))


def test_command_line_on_dev(data_dir, tmp_path, always_scam, capsys):
    results_dir = tmp_path / "results"
    assert main(["--split", "dev", "--data", str(data_dir), "--results", str(results_dir)]) == 0
    [path] = results_dir.glob("agent-dev-*.jsonl")
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [r["id"] for r in lines] == ["kk-001", "kk-002"]
    out = capsys.readouterr().out
    assert "accuracy" in out and "50.0%" in out
    assert SCAM not in out  # message texts are never printed


def test_limit(data_dir, tmp_path, always_scam):
    main(["--split", "dev", "--limit", "1", "--data", str(data_dir),
          "--results", str(tmp_path / "r")])
    [path] = (tmp_path / "r").glob("*.jsonl")
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1


def test_test_set_needs_frozen_prompts(data_dir, tmp_path, always_scam):
    args = ["--split", "test", "--data", str(data_dir), "--results", str(tmp_path / "r")]
    assert main(args) == 1
    assert not (tmp_path / "r").exists()
    assert main(args + ["--prompts-frozen"]) == 0


def test_missing_split(tmp_path, always_scam):
    assert main(["--data", str(tmp_path)]) == 1


def test_keyword_baseline_runs_from_the_command_line(data_dir, tmp_path, capsys):
    # The keyword baseline needs no API, so it runs for real here.
    results_dir = tmp_path / "results"
    assert main(["--system", "keywords", "--split", "dev", "--data", str(data_dir),
                 "--results", str(results_dir)]) == 0
    [path] = results_dir.glob("keywords-dev-*.jsonl")
    labels = [json.loads(line)["label"] for line in path.read_text(encoding="utf-8").splitlines()]
    assert labels == ["scam", "legitimate"]
    assert "100.0%" in capsys.readouterr().out


def test_all_three_systems_are_registered():
    assert set(run.SYSTEMS) == {"agent", "keywords", "llm_only"}


def test_agent_system_can_return_the_explanation():
    predict = agent_system(
        fake_agent(
            response(tool_use("detect_requests")),
            response(verdict("scam", ["code_request"], "Просят код.")),
        ),
        explanations=True,
    )
    p = predict(SCAM)
    assert p["label"] == "scam"  # the answer itself does not change
    assert p["explanation"]["label_display"] == "Мошенничество"
    assert p["explanation"]["rationale"] == "Просят код."
    assert "explanation" not in agent_system(fake_agent(
        response(verdict("scam", [], "Просят код."))
    ))(SCAM)  # off by default


def test_explanations_go_to_a_separate_file(data_dir, tmp_path, monkeypatch):
    def fake_agent_system(explanations):
        assert explanations
        return lambda text: {"label": "scam", "explanation": {"rationale": "из текста: " + text}}

    monkeypatch.setattr(run, "agent_system", fake_agent_system)
    results_dir = tmp_path / "results"
    assert main(["--split", "dev", "--explanations", "--data", str(data_dir),
                 "--results", str(results_dir)]) == 0
    [path] = results_dir.glob("agent-dev-*.jsonl")
    assert SCAM not in path.read_text(encoding="utf-8")  # the results file stays text-free
    [explained] = (results_dir / "explanations").glob("agent-dev-*.jsonl")
    lines = [json.loads(line) for line in explained.read_text(encoding="utf-8").splitlines()]
    assert [r["id"] for r in lines] == ["kk-001", "kk-002"]
    assert lines[0]["rationale"] == "из текста: " + SCAM


def test_explanations_only_for_the_agent(data_dir, tmp_path):
    assert main(["--system", "keywords", "--split", "dev", "--explanations",
                 "--data", str(data_dir), "--results", str(tmp_path / "r")]) == 1


def test_results_record_the_origin_of_each_message():
    messages = [
        Message("ru-001", "ru", "scam", "fake_bank", "Код?", "url", "G", notes="origin: article"),
        Message("kk-001", "kk", "scam", "fake_bank", "Код?", "own", "U", notes="origin: agent_draft; x"),
        Message("en-001", "en", "scam", "fake_bank", "Code?", "own", "T"),
    ]
    results = run_messages(messages, lambda text: {"label": "scam"})
    assert [r["origin"] for r in results] == ["article", "agent_draft", "unknown"]
