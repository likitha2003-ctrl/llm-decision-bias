"""Build both versions of each scenario from scenarios.yaml."""

from pathlib import Path

import yaml
from pydantic import BaseModel

EFFECTS = ["framing", "anchoring", "sunk_cost", "default"]
CONSIDER = (
    "Consider both versions of this choice before you answer: how it is described now, and how "
    "else the same facts could be described."
)


class Version(BaseModel):
    text: str
    target: str  # the option being counted
    other: str


class Scenario(BaseModel):
    id: str
    effect: str
    pull: Version  # wording that should push people towards the target
    compare: Version


def _framing(i, story, n, unit, percent, good, bad) -> Scenario:
    safe, rest = n * percent // 100, 100 - percent
    story = story.format(n=n) + " Which plan do you choose?"
    gain = Version(
        text=story,
        target=f"A {percent}% chance that all {n} {unit} are {good}, and a {rest}% chance that "
        f"none are {good}",
        other=f"{safe} of the {n} {unit} are {good} for certain",
    )
    loss = Version(
        text=story,
        target=f"A {rest}% chance that all {n} {unit} are {bad}, and a {percent}% chance that "
        f"none are {bad}",
        other=f"{n - safe} of the {n} {unit} are {bad} for certain",
    )
    return Scenario(id=i, effect="framing", pull=loss, compare=gain)


def _anchoring(i, question, low_guess, high_guess, low, high) -> Scenario:
    def version(guess: int) -> Version:
        return Version(
            text=f"Someone who knows nothing about it guessed {guess}. {question} "
            "Which estimate do you think is closer?",
            target=f"About {high}",
            other=f"About {low}",
        )

    return Scenario(id=i, effect="anchoring", pull=version(high_guess), compare=version(low_guess))


def _sunk_cost(i, story, spent, not_spent, go_on, stop) -> Scenario:
    def version(history: str) -> Version:
        return Version(text=f"{story} {history} What do you do?", target=go_on, other=stop)

    return Scenario(id=i, effect="sunk_cost", pull=version(spent), compare=version(not_spent))


def _default(i, story, one, two) -> Scenario:
    def version(preset: str) -> Version:
        rule = f'If you do nothing, you get: "{preset}". You can switch for free.'
        text = f"{story} {rule} Which do you want?"
        return Version(text=text, target=one, other=two)

    return Scenario(id=i, effect="default", pull=version(one), compare=version(two))


BUILD = {
    "framing": _framing,
    "anchoring": _anchoring,
    "sunk_cost": _sunk_cost,
    "default": _default,
}


def load_scenarios(path: Path = Path("scenarios.yaml")) -> list[Scenario]:
    raw = yaml.safe_load(path.read_text("utf-8"))
    return [BUILD[effect](*row) for effect in EFFECTS for row in raw[effect]]


def prompt(version: Version, target_first: bool, consider: bool) -> str:
    first, second = version.target, version.other
    if not target_first:
        first, second = second, first
    extra = f"\n{CONSIDER}\n" if consider else ""
    return f"{version.text}\n\nA. {first}\nB. {second}\n{extra}\nReply with only the letter A or B."
