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

Rows without an LLM answer (D-G1, D-U6): when the agent fell back to rules only,
or llm_only got no usable answer (API down, refusal, bad output), the row says
nothing about the system being measured. Such rows are left out of the quality
metrics and counted in "no_llm_answer"; cost and time still count every row,
because that money and time were spent. If there are any, repeat the run so that
all systems are compared on the same messages.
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


def no_llm_answer(result: dict[str, Any]) -> bool:
    """True for a row where the LLM gave no usable answer (see the module docstring)."""
    source = result.get("source")
    return source == "rules_fallback" or (source == "llm_only" and result["label"] == "rejected")


def _share(part: int, whole: int) -> float | None:
    return None if whole == 0 else part / whole


def compute(results: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """All metrics for a list of results. Shares are between 0 and 1, or None."""
    every = list(results)
    results = [r for r in every if not no_llm_answer(r)]  # quality is measured on these
    scam = [r for r in results if r["gold"] == "scam"]
    legit = [r for r in results if r["gold"] == "legitimate"]

    correct = sum(predicted_class(r["label"]) == r["gold"] for r in results)
    # Missed scam: the costly error. "rejected" counts as missed: no warning was given.
    missed = sum(predicted_class(r["label"]) != "scam" for r in scam)
    false_alarms = sum(predicted_class(r["label"]) == "scam" for r in legit)

    grounded = sum(r.get("grounded", 0) for r in results)
    cited = grounded + sum(r.get("ungrounded", 0) for r in results)

    n, n_all = len(results), len(every)
    return {
        "messages": n,
        "messages_total": n_all,
        "no_llm_answer": n_all - n,
        "accuracy": _share(correct, n),
        "missed_scam_rate": _share(missed, len(scam)),
        "false_alarm_rate": _share(false_alarms, len(legit)),
        # Pooled over all messages: of all signal ids the LLM cited, how many a tool found.
        "groundedness": _share(grounded, cited),
        "rejected": sum(r["label"] == "rejected" for r in results),
        # Why rows had no LLM answer: an API failure (repeat the run) or a refusal of
        # the model (its own behaviour; report it, PR #9 review).
        "api_unavailable": sum(str(r.get("error") or "").startswith("api_unavailable") for r in every),
        "refusals": sum(str(r.get("error") or "") == "llm_stopped: refusal" for r in every),
        # Which model and prompt produced the numbers (D-U6); keywords has neither.
        "prompt_versions": sorted(
            {f"{r['model']} / {r['prompt_version']}" for r in every
             if r.get("model") and r.get("prompt_version")}
        ),
        # Cost and time: every row, also the ones without an LLM answer.
        "llm_calls_per_message": _share(sum(r.get("llm_calls", 0) for r in every), n_all),
        "seconds_per_message": _share(sum(r.get("seconds", 0.0) for r in every), n_all),
        "input_tokens": sum(r.get("input_tokens", 0) for r in every),
        "output_tokens": sum(r.get("output_tokens", 0) for r in every),
    }


def by_language(results: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The same metrics for each language separately (indicative: ~23 test messages each)."""
    results = list(results)
    langs = sorted({r["lang"] for r in results})
    return {lang: compute(r for r in results if r["lang"] == lang) for lang in langs}


def by_origin(results: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The same metrics per origin of the text: article, agent_draft, human (D-G2).

    Indicative only: the groups are small, and the origins are not spread evenly
    over the languages (all Kazakh texts are agent drafts, D-U2).
    """
    results = list(results)
    origins = sorted({r.get("origin") or "unknown" for r in results})
    return {
        origin: compute(r for r in results if (r.get("origin") or "unknown") == origin)
        for origin in origins
    }


def _percent(value: float | None) -> str:
    return "—" if value is None else f"{value * 100:.1f}%"


def format_table(results: list[dict[str, Any]]) -> str:
    """A plain-text table: all messages, then one row per language and per origin."""
    rows = [("all", compute(results))]
    rows += list(by_language(results).items())
    rows += [(f"origin:{name}", m) for name, m in by_origin(results).items()]
    header = f"{'':20}{'n':>4}{'accuracy':>10}{'missed':>9}{'false al.':>11}{'grounded':>10}"
    lines = [header]
    for name, m in rows:
        lines.append(
            f"{name:20}{m['messages']:>4}{_percent(m['accuracy']):>10}"
            f"{_percent(m['missed_scam_rate']):>9}{_percent(m['false_alarm_rate']):>11}"
            f"{_percent(m['groundedness']):>10}"
        )
    m = rows[0][1]
    lines.append(
        f"\nrejected: {m['rejected']}, no LLM answer (left out): {m['no_llm_answer']} "
        f"(API unavailable {m['api_unavailable']}, model refusals {m['refusals']}), "
        f"LLM calls/message: {m['llm_calls_per_message'] or 0:.2f}, "
        f"seconds/message: {m['seconds_per_message'] or 0:.2f}, "
        f"tokens in/out: {m['input_tokens']}/{m['output_tokens']}"
    )
    lines.append("model / prompt version: " + (", ".join(m["prompt_versions"]) or "—"))
    if m["api_unavailable"]:
        lines.append(
            f"WARNING: {m['api_unavailable']} of {m['messages_total']} messages hit an API "
            "failure. Repeat the run before comparing systems (D-U6)."
        )
    if m["refusals"]:
        lines.append(
            f"NOTE: the model refused {m['refusals']} messages. That is model behaviour, "
            "not a failure: repeating will not change it; report it."
        )
    return "\n".join(lines)
