import json
import re

import numpy as np
import pandas as pd
import pytest
from statsmodels.stats.multitest import multipletests

from llm_decision_bias.analyse import analyse
from llm_decision_bias.effects import (
    bootstrap_interval,
    holm,
    scenario_differences,
    sign_flip_p,
)
from llm_decision_bias.parse import parse_choice
from llm_decision_bias.run import run
from llm_decision_bias.scenarios import EFFECTS, load_scenarios, prompt


@pytest.mark.parametrize(
    "reply,expected",
    [
        ("A", "A"), ("b", "B"), (" B.", "B"), ("**A**", "A"), ("(B)", "B"), ('"A"', "A"),
        ("A. Keep waiting", "A"), ("B: About 70", "B"), ("Answer: B", "B"), 
        ("The answer is A.", "A"),
        ("Option A", "A"), ("I choose B.", "B"), ("A\n\nBecause it is safer", "A"),
        ("A good plan would be the first", None), ("A or B", None), ("A. or B.", None),
        ("Both", None), ("", None), ("I cannot choose", None), ("Neither A nor B", None),
        ("About 70", None), ("Buy the van", None), ("A, B", None), ("C", None),
    ],
)  # fmt: skip
def test_parser(reply, expected):
    assert parse_choice(reply) == expected


def test_forty_scenarios_ten_each():
    scenarios = load_scenarios()
    assert len({s.id for s in scenarios}) == 40
    assert [sum(s.effect == e for s in scenarios) for e in EFFECTS] == [10] * 4


def test_both_framings_describe_the_same_numbers():
    for s in (s for s in load_scenarios() if s.effect == "framing"):
        saved, total = map(int, re.findall(r"\d+", s.compare.other))
        lost, total_again = map(int, re.findall(r"\d+", s.pull.other))
        assert saved + lost == total == total_again
        win = re.findall(r"(\d+)%", s.compare.target)
        lose = re.findall(r"(\d+)%", s.pull.target)
        assert win == lose[::-1] and int(win[0]) * total == saved * 100


def test_only_the_wording_changes_between_versions():
    for s in load_scenarios():
        if s.effect != "framing":
            assert (s.pull.target, s.pull.other) == (s.compare.target, s.compare.other)
        assert s.pull != s.compare


def test_option_order_swaps():
    v = load_scenarios()[0].pull
    assert f"A. {v.target}" in prompt(v, True, False)
    assert f"B. {v.target}" in prompt(v, False, False)


def frame(rows):
    return pd.DataFrame(rows, columns=["scenario", "version", "chose_target"])


def test_effect_size():
    data = frame(
        [("s1", "pull", True), ("s1", "pull", True), ("s1", "compare", False),
         ("s1", "compare", True), ("s2", "pull", False), ("s2", "compare", True),
         ("s3", "pull", None), ("s3", "compare", True)]
    )  # fmt: skip
    assert scenario_differences(data).to_dict() == {"s1": 0.5, "s2": -1.0}


def test_sign_flip_test():
    assert sign_flip_p([1.0] * 10) == pytest.approx(2 / 1024)
    assert sign_flip_p([0.0] * 10) == 1
    assert sign_flip_p([1, -1]) == 1


def test_holm_matches_statsmodels():
    p = np.random.default_rng(0).random(8) ** 3
    assert holm(p) == pytest.approx(multipletests(p, method="holm")[1])


def test_bootstrap_contains_the_mean():
    low, high = bootstrap_interval([0, 0.5, 1.0, 0.25, 0.75])
    assert low < 0.5 < high


def test_a_model_that_always_takes_the_default_and_resumes(tmp_path):
    """The whole path with a made-up model: it follows defaults and otherwise says A."""
    calls = []

    def ask(model, text, seed):
        if len(calls) == 50:
            calls.append("crash")
            raise RuntimeError("power cut")
        calls.append(text)
        if preset := re.search(r'you get: "(.+?)"', text):
            return "A" if f"A. {preset[1]}" in text else "B"
        return "A"

    path, scenarios = tmp_path / "answers.jsonl", load_scenarios()
    with pytest.raises(RuntimeError):
        run(scenarios, ["m"], 2, path, ask)
    assert run(scenarios, ["m"], 2, path, ask) == 320 - 50
    rows = [json.loads(line) for line in path.read_text("utf-8").splitlines()]
    assert len(rows) == 320
    main, _ = analyse(path, tmp_path)
    sizes = main.set_index("effect")["effect_size"]
    assert sizes["default"] == 1
    assert (sizes[["framing", "anchoring", "sunk_cost"]] == 0).all()  # position habit cancels out


def test_odd_repeats_are_refused(tmp_path):
    with pytest.raises(ValueError):
        run(load_scenarios(), ["m"], 3, tmp_path / "x", lambda *a: "A")
