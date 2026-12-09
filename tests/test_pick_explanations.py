"""Tests for picking the explanations to rate. Messages are generated, not real."""

from eval.dataset import Message, write_messages
from eval.pick_explanations import main, pick_ids


def make_messages():
    return [
        Message(f"ru-{label[0]}{i:02d}", "ru", label, "personal", "text", "own", "U")
        for label in ("scam", "legitimate")
        for i in range(15)
    ]


def test_ten_scam_and_ten_legitimate():
    ids = pick_ids(make_messages())
    assert len(ids) == len(set(ids)) == 20
    assert sum(i.startswith("ru-s") for i in ids) == 10
    assert sum(i.startswith("ru-l") for i in ids) == 10


def test_same_ids_every_time_and_in_any_order():
    messages = make_messages()
    assert pick_ids(messages) == pick_ids(list(reversed(messages)))
    assert pick_ids(messages, seed=1) != pick_ids(messages, seed=2)


def test_command_line_prints_ids_only(tmp_path, capsys):
    write_messages(tmp_path / "test" / "messages.csv", make_messages())
    assert main(["--data", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert len(out.split()) == 20
    assert "text" not in out
