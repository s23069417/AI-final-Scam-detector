"""Tests for the baselines. Texts are invented; no test calls the real API."""

import pytest

from eval.baselines import keywords_system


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
