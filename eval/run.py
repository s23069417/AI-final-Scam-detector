"""Run a system over the labelled messages and report the metrics.

Owner: Ulzhan.

    python -m eval.run --split dev                  # the agent on the dev set
    python -m eval.run --split dev --limit 5        # a quick try on 5 messages
    python -m eval.run --split test --prompts-frozen  # final run (PLAN.md: after 8 Dec)

A "system" is a function text -> prediction dict:
    agent      the product (LLM + tools + safety floor)
    keywords   baseline 1: scam if any typical scam word appears (no LLM, free)
    llm_only   baseline 2: the same LLM, one request, no tools
For example: python -m eval.run --system keywords --split dev

Results go to eval/results/<system>-<split>-<time>.jsonl, one line per message.
They hold ids, labels and numbers, never the message text, so a results file
of the test set can be shared without showing the test messages.

Errors: a message the agent rejects (empty or too long) is recorded as
"rejected". Any other exception stops the run on purpose: a wrong API key or
model name must not turn into a silent "rules only" evaluation (D6).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Callable

from eval.baselines import keywords_system, llm_only_system
from eval.dataset import Message, load_messages, origin_of
from eval.metrics import format_table
from eval.split import DATA_DIR

RESULTS_DIR = Path(__file__).resolve().parent / "results"

Prediction = dict[str, Any]
PredictFunction = Callable[[str], Prediction]


def agent_system(agent: Any = None) -> PredictFunction:
    """The product: the LLM agent with its tools (scam_detector/agent.py)."""
    from scam_detector.agent import InvalidMessageError, ScamAgent

    agent = agent or ScamAgent()

    def predict(text: str) -> Prediction:
        try:
            verdict = agent.analyze(text)
        except InvalidMessageError as exc:
            return {"label": "rejected", "error": str(exc)}
        stats = verdict.stats
        llm_answered = verdict.source == "agent"
        return {
            "label": verdict.label,
            "source": verdict.source,
            "error": verdict.error,
            "llm_label": verdict.llm_label,
            "raised_by_floor": verdict.raised_by_floor,
            "signals": sorted({s.id for s in verdict.signals}),
            # Groundedness only counts what the LLM cited. A rules-only fallback
            # lists every signal as "cited", which would look like 100% grounded.
            "grounded": len({s.id for s in verdict.cited}) if llm_answered else 0,
            "ungrounded": len(verdict.ungrounded_ids) if llm_answered else 0,
            "llm_calls": stats.get("llm_calls", 0),
            "input_tokens": stats.get("input_tokens", 0),
            "output_tokens": stats.get("output_tokens", 0),
            "tools_called_by_llm": stats.get("tools_called_by_llm", []),
            "tool_errors": stats.get("tool_errors", []),
            "model": stats.get("model"),
            "prompt_version": stats.get("prompt_version"),
        }

    return predict


SYSTEMS: dict[str, Callable[[], PredictFunction]] = {
    "agent": agent_system,
    "keywords": keywords_system,
    "llm_only": llm_only_system,
}


def run_messages(
    messages: list[Message],
    predict: PredictFunction,
    *,
    progress: Callable[[str], None] = lambda line: None,
) -> list[dict[str, Any]]:
    """Run `predict` on every message. Returns one result dict per message."""
    results = []
    for number, message in enumerate(messages, start=1):
        started = time.monotonic()
        prediction = predict(message.text)
        result = {
            "id": message.id,
            "lang": message.lang,
            "category": message.category,
            "origin": origin_of(message.notes),  # article / agent_draft / human (D-G2)
            "gold": message.label,
            **prediction,
            "seconds": round(time.monotonic() - started, 3),
        }
        results.append(result)
        progress(f"{number}/{len(messages)}")
    return results


def save_results(results: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for result in results:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.run")
    parser.add_argument("--system", choices=sorted(SYSTEMS), default="agent")
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument("--limit", type=int, help="only the first N messages (a quick try)")
    parser.add_argument("--offline", action="store_true", help="do not follow short links")
    parser.add_argument(
        "--prompts-frozen",
        action="store_true",
        help="required for the test set: prompts are frozen (PLAN.md section 4)",
    )
    parser.add_argument("--data", type=Path, default=DATA_DIR)
    parser.add_argument("--results", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    if args.split == "test" and not args.prompts_frozen:
        print(
            "The test set is run once, after the prompts are frozen (PLAN.md section 4).\n"
            "Add --prompts-frozen if that is the case.",
            file=sys.stderr,
        )
        return 1
    if args.offline:
        os.environ["SCAM_LINKS_OFFLINE"] = "1"

    path = args.data / args.split / "messages.csv"
    if not path.exists():
        print(f"{path} does not exist. Run python -m eval.split first.", file=sys.stderr)
        return 1
    messages = load_messages(path)[: args.limit]

    from dotenv import load_dotenv

    load_dotenv()  # ANTHROPIC_API_KEY and SCAM_MODEL from .env, never from the code
    predict = SYSTEMS[args.system]()
    results = run_messages(
        messages, predict, progress=lambda line: print(line, end="\r", file=sys.stderr)
    )

    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = args.results / f"{args.system}-{args.split}-{stamp}.jsonl"
    save_results(results, out)
    print(f"\n{args.system} on {args.split}: results in {out}\n")
    print(format_table(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
