"""Metrics from PLAN.md section 4, computed from the results of one evaluation run.

Owner: Ulzhan.

One result is a dict per message (written by eval/run.py), for example:

    {"id": "kk-001", "lang": "kk", "gold": "scam", "label": "suspicious",
     "source": "agent", "error": None, "grounded": 2, "ungrounded": 0,
     "llm_calls": 3, "input_tokens": 2500, "output_tokens": 180, "seconds": 2.4}

How labels are compared (PLAN.md): the gold label is "scam" or "legitimate";
the system's "suspicious" counts as "scam". A message the system rejected
(label "rejected", e.g. empty text) gave the user no verdict at all, so it is
never counted as correct and never as a detected scam.
"""

from __future__ import annotations

from typing import Any, Iterable

SCAM_LIKE = ("scam", "suspicious")


def predicted_class(label: str) -> str | None:
    """Map the system's label to a gold class; None for "rejected"."""
    if label in SCAM_LIKE:
        return "scam"
    if label == "legitimate":
        return "legitimate"
    return None


def _share(part: int, whole: int) -> float | None:
    return None if whole == 0 else part / whole


def compute(results: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """All metrics for a list of results. Shares are between 0 and 1, or None."""
    results = list(results)
    scam = [r for r in results if r["gold"] == "scam"]
    legit = [r for r in results if r["gold"] == "legitimate"]

    correct = sum(predicted_class(r["label"]) == r["gold"] for r in results)
    # Missed scam: the costly error. "rejected" counts as missed: no warning was given.
    missed = sum(predicted_class(r["label"]) != "scam" for r in scam)
    false_alarms = sum(predicted_class(r["label"]) == "scam" for r in legit)

    grounded = sum(r.get("grounded", 0) for r in results)
    cited = grounded + sum(r.get("ungrounded", 0) for r in results)

    n = len(results)
    return {
        "messages": n,
        "accuracy": _share(correct, n),
        "missed_scam_rate": _share(missed, len(scam)),
        "false_alarm_rate": _share(false_alarms, len(legit)),
        # Pooled over all messages: of all signal ids the LLM cited, how many a tool found.
        "groundedness": _share(grounded, cited),
        "rejected": sum(r["label"] == "rejected" for r in results),
        "rules_fallbacks": sum(r.get("source") == "rules_fallback" for r in results),
        "llm_calls_per_message": _share(sum(r.get("llm_calls", 0) for r in results), n),
        "seconds_per_message": _share(sum(r.get("seconds", 0.0) for r in results), n),
        "input_tokens": sum(r.get("input_tokens", 0) for r in results),
        "output_tokens": sum(r.get("output_tokens", 0) for r in results),
    }


def by_language(results: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The same metrics for each language separately (indicative: ~23 test messages each)."""
    results = list(results)
    langs = sorted({r["lang"] for r in results})
    return {lang: compute(r for r in results if r["lang"] == lang) for lang in langs}


def _percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def format_table(results: list[dict[str, Any]]) -> str:
    """A plain-text table: one row for all messages, then one per language."""
    rows = [("all", compute(results))] + list(by_language(results).items())
    header = f"{'':6}{'n':>4}{'accuracy':>10}{'missed':>9}{'false al.':>11}{'grounded':>10}"
    lines = [header]
    for name, m in rows:
        lines.append(
            f"{name:6}{m['messages']:>4}{_percent(m['accuracy']):>10}"
            f"{_percent(m['missed_scam_rate']):>9}{_percent(m['false_alarm_rate']):>11}"
            f"{_percent(m['groundedness']):>10}"
        )
    m = rows[0][1]
    lines.append(
        f"\nrejected: {m['rejected']}, rules fallbacks: {m['rules_fallbacks']}, "
        f"LLM calls/message: {m['llm_calls_per_message'] or 0:.2f}, "
        f"seconds/message: {m['seconds_per_message'] or 0:.2f}, "
        f"tokens in/out: {m['input_tokens']}/{m['output_tokens']}"
    )
    return "\n".join(lines)
