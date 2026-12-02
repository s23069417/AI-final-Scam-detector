"""Tests for the baselines. Texts are invented; no test calls the real API."""

import json

import anthropic
import httpx2
import pytest

from eval.baselines import BASELINE_FORMAT, keywords_system, llm_only_system
from tests.fakes import FakeClient, response, text


@pytest.mark.parametrize(
    "text",
    [
        "Срочно продиктуйте код из СМС",
        "Сіз 500 000 ₸ ұтып алдыңыз!",
        "Your account will be suspended",
        "Перейдите по ссылке http://example.top",
    ],
)
def test_keywords_flag_typical_scam_words(text):
    p = keywords_system()(text)
    assert p["label"] == "scam"
    assert p["keywords_found"]
    assert p["llm_calls"] == 0


def test_keywords_say_legitimate_without_any_keyword():
    p = keywords_system()("Ертең сабақ сағат 9-да басталады.")
    assert p["label"] == "legitimate"
    assert p["keywords_found"] == []


def test_keywords_have_no_context_by_design():
    # A real bank code warning is flagged too: this is the weakness the agent should fix.
    p = keywords_system()("Код 4821. Никому не сообщайте.")
    assert p["label"] == "scam"


def test_keywords_reject_empty_text():
    assert keywords_system()("  ")["label"] == "rejected"


# ------------------------------------------------------------------ llm_only

REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def answer(label, rationale="Причина."):
    return response(text(json.dumps({"label": label, "rationale": rationale})))


def baseline(*script):
    client = FakeClient(*script)
    return client, llm_only_system(client, model="test-model", effort="low")


def test_llm_only_one_call_without_tools():
    client, predict = baseline(answer("suspicious"))
    p = predict("Срочно продиктуйте код")
    assert p["label"] == "suspicious"
    assert p["source"] == "llm_only"
    assert (p["llm_calls"], p["input_tokens"], p["output_tokens"]) == (1, 100, 20)
    [call] = client.calls
    assert call["model"] == "test-model"
    assert "tools" not in call  # the whole point of this baseline
    assert call["output_config"] == {"effort": "low", "format": BASELINE_FORMAT}
    assert "<message>" in call["messages"][0]["content"]


def test_llm_only_has_no_safety_floor():
    # The agent would raise this to "suspicious"; the baseline keeps the LLM's answer.
    _, predict = baseline(answer("legitimate"))
    assert predict("Продиктуйте код из СМС")["label"] == "legitimate"


def test_llm_only_bad_output_is_rejected():
    _, predict = baseline(response(text("not json")))
    assert predict("текст")["label"] == "rejected"
    _, predict = baseline(answer("maybe"))
    assert predict("текст")["error"] == "bad_output"


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_llm_only_stopped(stop):
    _, predict = baseline(response(text("{}"), stop_reason=stop))
    p = predict("текст")
    assert p["label"] == "rejected"
    assert p["error"] == f"llm_stopped: {stop}"


def test_llm_only_outage_is_recorded_not_raised():
    _, predict = baseline(anthropic.APIConnectionError(request=REQUEST))
    p = predict("текст")
    assert p["label"] == "rejected"
    assert p["error"].startswith("api_unavailable")


def test_llm_only_configuration_error_stops_the_run():
    bad_key = anthropic.AuthenticationError(
        "bad key", response=httpx2.Response(401, request=REQUEST), body=None
    )
    _, predict = baseline(bad_key)
    with pytest.raises(anthropic.AuthenticationError):
        predict("текст")


def test_llm_only_same_input_rules_as_agent():
    client, predict = baseline()
    assert predict("")["label"] == "rejected"
    assert predict("x" * 5001)["label"] == "rejected"
    assert client.calls == []  # no API call for rejected input


def test_llm_only_does_not_keep_the_rationale():
    # The rationale can retell a test message, so results must not contain it (PR #9 review).
    _, predict = baseline(answer("scam", "Здесь пересказ сообщения: продиктуйте код"))
    p = predict("текст")
    assert "rationale" not in p
    assert "пересказ" not in json.dumps(p, ensure_ascii=False)
