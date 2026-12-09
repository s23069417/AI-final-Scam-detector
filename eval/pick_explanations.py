"""Pick the test messages whose explanations people will rate (0-2).

Owner: Ulzhan.

    python -m eval.pick_explanations        # prints 20 ids: 10 scam + 10 legitimate

The ids are picked before anyone sees the agent's answers, with a fixed seed,
so nobody can choose "nice" examples. The script reads only ids and labels and
prints only ids, never the message text.
"""

from __future__ import annotations

import argparse
import random
from pathlib import Path

from eval.dataset import Message, load_messages
from eval.split import DATA_DIR

SEED = 42
PER_LABEL = 10


def pick_ids(messages: list[Message], *, per_label: int = PER_LABEL, seed: int = SEED) -> list[str]:
    """per_label scam ids and per_label legitimate ids, chosen at random with a fixed seed."""
    rng = random.Random(seed)
    picked = []
    for label in ("scam", "legitimate"):
        ids = sorted(m.id for m in messages if m.label == label)  # input order must not matter
        picked += sorted(rng.sample(ids, per_label))
    return picked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m eval.pick_explanations")
    parser.add_argument("--data", type=Path, default=DATA_DIR)
    args = parser.parse_args(argv)
    messages = load_messages(args.data / "test" / "messages.csv")
    print(" ".join(pick_ids(messages)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
