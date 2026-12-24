"""Follow PLAN.md: effects, intervals, corrected tests, and the chart."""

from pathlib import Path

import pandas as pd

from .effects import bootstrap_interval, holm, scenario_differences, sign_flip_p
from .scenarios import EFFECTS

NAMES = {
    "framing": "Framing",
    "anchoring": "Anchoring",
    "sunk_cost": "Sunk cost",
    "default": "Default",
}


def _row(values: pd.Series, **labels) -> dict:
    low, high = bootstrap_interval(values)
    return {**labels, "scenarios": len(values), "effect_size": values.mean(),
            "low": low, "high": high, "p": sign_flip_p(values)}  # fmt: skip


def effect_table(answers: pd.DataFrame) -> pd.DataFrame:
    """The main result: the plain condition, one row per model and effect."""
    plain = answers[~answers["consider"]]
    rows = []
    for model in sorted(plain["model"].unique()):
        for effect in EFFECTS:
            part = plain[(plain["model"] == model) & (plain["effect"] == effect)]
            missing = part["chose_target"].isna().mean()
            rows.append(
                _row(scenario_differences(part), model=model, effect=effect)
                | {
                    "target_rate": part["chose_target"].dropna().astype(float).mean(),
                    "unreadable": missing,
                    "reliable": missing <= 0.2,
                }
            )
    table = pd.DataFrame(rows)
    table["p_holm"] = holm(table["p"])
    table["found"] = table["p_holm"] < 0.05
    return table


def instruction_table(answers: pd.DataFrame) -> pd.DataFrame:
    """Does "consider both versions" shrink the effect? Positive change means it shrank."""
    rows = []
    for model in sorted(answers["model"].unique()):
        for effect in EFFECTS:
            part = answers[(answers["model"] == model) & (answers["effect"] == effect)]
            plain = scenario_differences(part[~part["consider"]])
            considered = scenario_differences(part[part["consider"]])
            rows.append(
                _row((plain - considered).dropna(), model=model, effect=effect)
                | {"plain": plain.mean(), "with_instruction": considered.mean()}
            )
    table = pd.DataFrame(rows).rename(columns={"effect_size": "change"})
    table["p_holm"] = holm(table["p"])
    table["clear_change"] = table["p_holm"] < 0.05
    return table


def extra_tables(answers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Not in PLAN.md. These help to read the results and are not evidence of anything new.

    First: each scenario's own difference. Second: how often a model picked whatever was option A.
    """
    plain = answers[~answers["consider"]]
    rows = [
        {"model": model, "effect": effect, "scenario": scenario, "difference": value}
        for (model, effect), part in plain.groupby(["model", "effect"])
        for scenario, value in scenario_differences(part).items()
    ]
    readable = answers.dropna(subset=["chose_target"])
    said_a = readable["chose_target"].astype(bool) == readable["target_first"]
    habit = said_a.groupby([readable["model"], readable["effect"]]).mean().rename("said_a")
    overall = said_a.groupby(readable["model"]).mean().rename("said_a").reset_index()
    return pd.DataFrame(rows), pd.concat([overall.assign(effect="all"), habit.reset_index()])


def chart(table: pd.DataFrame, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4))
    models = sorted(table["model"].unique())
    for k, (model, color) in enumerate(
        zip(models, ["#2a78d6", "#d2601a", "#4d8c57"], strict=False)
    ):
        rows = table[table["model"] == model].set_index("effect").loc[EFFECTS]
        y = [-i + (0.5 * (len(models) - 1) - k) * 0.24 for i in range(len(EFFECTS))]
        error = [rows["effect_size"] - rows["low"], rows["high"] - rows["effect_size"]]
        ax.errorbar(rows["effect_size"], y, xerr=error, fmt="none", ecolor=color, lw=2)
        for value, height, found in zip(rows["effect_size"], y, rows["found"], strict=True):
            ax.plot(value, height, "o", ms=8, mec=color, mew=2, mfc=color if found else "white")
        ax.plot([], [], "o", color=color, label=model)
    ax.axvline(0, color="#8a8a85", lw=1, ls="--")
    ax.set_yticks([-i for i in range(len(EFFECTS))], [NAMES[e] for e in EFFECTS])
    ax.set_xlim(-1.05, 1.05)
    ax.set_xlabel("Effect size (above 0 = same direction as people). Filled = passed the Holm test")
    ax.set_title("How much wording alone changed the choice", loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def analyse(path: Path, out: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    answers = pd.read_json(path, lines=True)
    main, instruction = effect_table(answers), instruction_table(answers)
    main.round(4).to_csv(out / "effects.csv", index=False)
    instruction.round(4).to_csv(out / "instruction.csv", index=False)
    differences, habit = extra_tables(answers)
    differences.round(4).to_csv(out / "extra_scenarios.csv", index=False)
    habit[["model", "effect", "said_a"]].round(4).to_csv(out / "extra_said_a.csv", index=False)
    chart(main, out / "effects.png")
    return main, instruction
