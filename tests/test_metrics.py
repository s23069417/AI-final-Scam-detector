"""Tests for the evaluation metrics, on hand-made results."""

import pytest

from eval.metrics import (
    by_language,
    by_origin,
    compute,
    format_table,
    no_llm_answer,
    predicted_class,
)


def result(gold, label, lang="kk", **extra):
    return {"id": "x", "lang": lang, "gold": gold, "label": label, **extra}


def test_predicted_class():
    assert predicted_class("scam") == "scam"
    assert predicted_class("suspicious") == "scam"  # PLAN.md: suspicious counts as scam
    assert predicted_class("legitimate") == "legitimate"
    assert predicted_class("rejected") is None


def test_confusion_counts():
    results = [
        result("scam", "scam"),  # caught
        result("scam", "suspicious"),  # caught
        result("scam", "legitimate"),  # missed
        result("scam", "rejected"),  # missed: the user got no warning
        result("legitimate", "legitimate"),  # correct
        result("legitimate", "suspicious"),  # false alarm
    ]
    m = compute(results)
    assert m["messages"] == 6
    assert m["accuracy"] == pytest.approx(3 / 6)
    assert m["missed_scam_rate"] == pytest.approx(2 / 4)
    assert m["false_alarm_rate"] == pytest.approx(1 / 2)
    assert m["rejected"] == 1


def test_rejected_legitimate_is_wrong_but_not_a_false_alarm():
    m = compute([result("legitimate", "rejected")])
    assert m["accuracy"] == 0
    assert m["false_alarm_rate"] == 0


def test_groundedness_is_pooled_over_messages():
    m = compute(
        [
            result("scam", "scam", grounded=3, ungrounded=1),
            result("scam", "scam", grounded=0, ungrounded=0),  # cited nothing
            result("legitimate", "legitimate", grounded=1, ungrounded=0),
        ]
    )
    assert m["groundedness"] == pytest.approx(4 / 5)


def test_cost_and_time():
    m = compute(
        [
            result("scam", "scam", llm_calls=3, seconds=2.0, input_tokens=1000, output_tokens=100),
            result("scam", "scam", llm_calls=1, seconds=1.0, input_tokens=500, output_tokens=50,
                   source="rules_fallback"),
        ]
    )
    assert m["llm_calls_per_message"] == 2
    assert m["seconds_per_message"] == 1.5
    assert (m["input_tokens"], m["output_tokens"]) == (1500, 150)
    assert m["no_llm_answer"] == 1  # left out of quality, but its cost still counts


def test_empty_groups_give_none_not_a_crash():
    m = compute([result("scam", "scam")])
    assert m["false_alarm_rate"] is None  # no legitimate messages
    assert m["groundedness"] is None  # nothing cited
    assert compute([])["accuracy"] is None


def test_by_language():
    langs = by_language([result("scam", "scam", "kk"), result("scam", "legitimate", "ru")])
    assert langs["kk"]["accuracy"] == 1
    assert langs["ru"]["missed_scam_rate"] == 1


def test_format_table():
    table = format_table([result("scam", "scam", "kk"), result("legitimate", "scam", "en")])
    lines = table.splitlines()
    assert lines[1].split()[:3] == ["all", "2", "50.0%"]
    assert any(line.startswith("en") for line in lines)
    assert "—" in table  # a share that cannot be computed is shown as a dash


def test_rows_without_llm_answer_are_left_out_of_quality():
    # D-G1 / D-U6: a rules-only fallback of the agent and a failed llm_only call say
    # nothing about the system, so they do not count as right or wrong.
    results = [
        result("scam", "scam", source="agent"),
        result("scam", "scam", source="rules_fallback", error="api_unavailable: X"),
        result("legitimate", "rejected", source="llm_only", error="api_unavailable: X"),
        result("scam", "rejected", error="The message is empty."),  # input rule: still counted
    ]
    m = compute(results)
    assert (m["messages"], m["messages_total"], m["no_llm_answer"]) == (2, 4, 2)
    assert m["accuracy"] == 0.5
    assert m["missed_scam_rate"] == 0.5
    assert m["rejected"] == 1


def test_no_llm_answer():
    assert no_llm_answer({"source": "rules_fallback", "label": "scam"})
    assert no_llm_answer({"source": "llm_only", "label": "rejected"})
    assert not no_llm_answer({"source": "llm_only", "label": "scam"})
    assert not no_llm_answer({"source": "keywords", "label": "legitimate"})
    assert not no_llm_answer({"label": "rejected"})


def test_by_origin():
    origins = by_origin(
        [
            result("scam", "scam", origin="article"),
            result("scam", "legitimate", origin="agent_draft"),
            result("scam", "scam"),  # no origin recorded
        ]
    )
    assert set(origins) == {"article", "agent_draft", "unknown"}
    assert origins["article"]["accuracy"] == 1
    assert origins["agent_draft"]["accuracy"] == 0


def test_table_shows_origins_and_warns_about_missing_answers():
    table = format_table(
        [
            result("scam", "scam", origin="human"),
            result("scam", "scam", origin="human", source="rules_fallback"),
        ]
    )
    assert any(line.startswith("origin:human") for line in table.splitlines())
    assert "WARNING: 1 of 2 messages got no LLM answer" in table
