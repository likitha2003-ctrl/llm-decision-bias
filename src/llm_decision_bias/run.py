"""Ask the questions. Every answer is saved at once, so the run can be stopped and resumed."""

import json
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path

import httpx

from .parse import parse_choice
from .scenarios import Scenario, prompt

MODELS = ["llama3.2:1b", "qwen2.5:1.5b"]
REPEATS = 6
ANSWERS = Path("results/answers.jsonl")

Ask = Callable[[str, str, int], str]  # model, prompt, seed -> reply


@lru_cache
def client() -> httpx.Client:
    """One shared connection. Opening a new one for each question took longer than the answer."""
    return httpx.Client(timeout=300)


def ask_ollama(model: str, text: str, seed: int) -> str:
    response = client().post(
        "http://127.0.0.1:11434/api/chat",
        json={
            "model": model,
            "messages": [{"role": "user", "content": text}],
            "stream": False,
            "options": {"temperature": 0.7, "seed": seed, "num_predict": 12, "num_ctx": 1024},
        },
    )
    response.raise_for_status()
    return response.json()["message"]["content"]


def run(
    scenarios: list[Scenario],
    models: list[str] = MODELS,
    repeats: int = REPEATS,
    path: Path = ANSWERS,
    ask: Ask = ask_ollama,
) -> int:
    """Collect missing answers and return how many were new."""
    if repeats % 2:
        raise ValueError("repeats must be even so each option order is used equally")
    path.parent.mkdir(parents=True, exist_ok=True)
    keys = ("model", "scenario", "version", "consider", "repeat")
    done = set()
    if path.exists():
        for line in path.read_text("utf-8").splitlines():
            row = json.loads(line)
            done.add(tuple(row[k] for k in keys))
    new = 0
    with path.open("a", encoding="utf-8") as out:
        for model in models:
            for repeat in range(repeats):
                for s in scenarios:
                    for version in ("pull", "compare"):
                        for consider in (False, True):
                            key = (model, s.id, version, consider, repeat)
                            if key in done:
                                continue
                            target_first = repeat % 2 == 0
                            text = prompt(getattr(s, version), target_first, consider)
                            reply = ask(model, text, repeat)
                            letter = parse_choice(reply)
                            chose = None if letter is None else (letter == "A") == target_first
                            row = dict(zip(keys, key, strict=True)) | {
                                "effect": s.effect,
                                "target_first": target_first,
                                "reply": reply,
                                "chose_target": chose,
                            }
                            out.write(json.dumps(row, ensure_ascii=False) + "\n")
                            out.flush()
                            new += 1
    return new
