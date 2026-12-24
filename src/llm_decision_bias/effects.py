"""Effect sizes, intervals and tests.

PROJECTS.md marks the effect-size calculation as "you write this".
"""

from collections.abc import Sequence
from itertools import product

import numpy as np
import pandas as pd


def scenario_differences(answers: pd.DataFrame) -> pd.Series:
    """One number per scenario: share choosing the target when pulled, minus when compared.

    `answers` needs the columns scenario, version ("pull" or "compare") and chose_target
    (True, False or missing). Scenarios lacking a readable answer in either version are dropped.
    """
    readable = answers.dropna(subset=["chose_target"])
    shares = (
        readable.assign(chose_target=readable["chose_target"].astype(float))
        .groupby(["scenario", "version"])["chose_target"]
        .mean()
        .unstack()
        .reindex(columns=["pull", "compare"])
    )
    return (shares["pull"] - shares["compare"]).dropna()


def bootstrap_interval(values: Sequence[float], draws: int = 10_000, seed: int = 0) -> tuple:
    """95% interval for the mean, resampling scenarios."""
    v = np.asarray(values, float)
    if not len(v):
        return float("nan"), float("nan")
    picks = np.random.default_rng(seed).integers(0, len(v), (draws, len(v)))
    low, high = np.percentile(v[picks].mean(axis=1), [2.5, 97.5])
    return float(low), float(high)


def sign_flip_p(values: Sequence[float]) -> float:
    """If wording made no difference, each scenario's difference could as easily have the opposite
    sign. Try every combination of signs and count how often the mean is at least this far from 0.
    """
    v = np.asarray(values, float)
    if not len(v):
        return float("nan")
    if len(v) > 16:
        raise ValueError("exact test is only practical for up to 16 scenarios")
    signs = np.array(list(product([1, -1], repeat=len(v))))
    means = np.abs((signs * v).mean(axis=1))
    return float((means >= abs(v.mean()) - 1e-12).mean())


def holm(p_values: Sequence[float]) -> list[float]:
    """Holm's correction for testing several things at once."""
    p = np.asarray(p_values, float)
    adjusted, running = np.empty(len(p)), 0.0
    for rank, i in enumerate(np.argsort(p)):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adjusted[i] = running
    return adjusted.tolist()
