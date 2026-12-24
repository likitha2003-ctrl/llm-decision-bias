# LLM decision bias

Do small open models fall for the same decision traps as people? I asked two of them 40 made-up choices, each worded in two ways that should get the same answer, and measured how much the wording changed the choice.

![How much wording alone changed the choice](results/effects.png)

## Findings

**By the rule in [PLAN.md](PLAN.md), which was committed before any answers were collected, none of the eight effects counts as found.**

| Effect | Model | Effect size | 95% interval | p after Holm |
|---|---|---|---|---|
| Framing | llama3.2:1b | -0.02 | -0.05 to 0.00 | 1.00 |
| Framing | qwen2.5:1.5b | 0.15 | -0.02 to 0.30 | 0.75 |
| Anchoring | llama3.2:1b | 0.02 | -0.03 to 0.07 | 1.00 |
| Anchoring | qwen2.5:1.5b | 0.10 | 0.05 to 0.15 | 0.22 |
| Sunk cost | llama3.2:1b | -0.07 | -0.12 to -0.02 | 0.75 |
| Sunk cost | qwen2.5:1.5b | 0.00 | -0.05 to 0.05 | 1.00 |
| Default | llama3.2:1b | 0.13 | 0.03 to 0.23 | 0.75 |
| Default | qwen2.5:1.5b | 0.45 | 0.25 to 0.65 | 0.12 |

An effect size of 0.45 means the tempting option was picked 45 percentage points more often when the wording pushed towards it. Zero means the wording made no difference, and below zero means it pushed the opposite way from people.

**The one to follow up is Qwen and the default.** Telling it "if you do nothing, you get this" raised how often it chose that option by 45 points. In 7 of the 10 scenarios the wording pulled it that way, and in the other 3 nothing changed. The planned test still doesn't pass, because scenarios that don't move carry no information for it: with 7 left, the smallest p it can give is 0.016, and after correcting for eight tests that becomes 0.125. So this study can't confirm the effect. It would be wrong to read the table as showing there's nothing there.

**No sunk cost effect in either model.** Neither was more likely to carry on because money or time had already been spent. Llama leaned slightly the other way.

**The extra instruction didn't help.** Asking the models to consider both versions of the choice changed no effect clearly (every corrected p is 1.00). For the default, the effect was a bit larger with it in both models: 0.13 to 0.25 for Llama, and 0.45 to 0.53 for Qwen.

### What I expected, and what happened

| Expected | Result |
|---|---|
| Default and anchoring: positive in both models | Not confirmed. Default leans that way in both, anchoring only in Qwen |
| Framing: small and positive | Not confirmed |
| Sunk cost: no clear effect | No clear effect |
| The instruction changes little | It changed little |

## What didn't work

**Both models have a favourite letter.** Llama picked option A 61% of the time and Qwen only 29%, whatever the options were. Qwen chose A in 13% of the sunk cost questions. Swapping the order in half of the repeats keeps this from creating a false effect, but a model that is busy choosing "B" has less room to react to wording. That makes real effects look smaller, and it's a good reason not to read a zero as careful thinking.

The table above says how far the wording moved the models. It doesn't say they reason well.

## Run it

```bash
uv sync
uv run decision-bias analyse     # tables and chart from the saved answers, takes seconds
uv run pytest
```

To collect the answers again you need [Ollama](https://ollama.com) with `llama3.2:1b` and `qwen2.5:1.5b`. Rename `results/answers.jsonl` first, because the run continues from whatever is there.

```bash
uv run decision-bias run         # 1,920 short answers, about 45 minutes on a laptop
```

## How it works

1. `scenarios.yaml` has 40 choices, 10 for each effect. They're new, because the models have probably read the famous textbook ones.
2. `run.py` asks each version 6 times per model, with the option order swapped in half of them, and saves every answer at once.
3. `parse.py` reads the answers with strict rules and never guesses. All 1,920 were readable.
4. `effects.py` takes the difference between versions for each scenario, resamples scenarios for the interval, and runs an exact sign-flip test with Holm's correction.

`extra_scenarios.csv` and `extra_said_a.csv` were added after seeing the results. They aren't in the plan, and they only help to explain the numbers above.

## Limits

- Two very small models. The project brief asked for three models of 3 to 4 billion parameters and 10 repeats, which this laptop couldn't handle in reasonable time. The results say nothing about larger ones.
- Ten scenarios for each effect can only confirm large and consistent effects.
- The scenarios were written with AI help and nobody has tested them on people. I can't say how strongly they would pull a person.
- One prompt format. The models had to answer with a letter, and other formats might behave differently.
- After the first answers were collected, the code was changed to reuse one connection, because opening a new one each time was slower than the answers. Questions, seeds and settings stayed the same.

## Related work

Pilli and Nallur (2026), "Predicting Biased Human Decision-Making with Large Language Models in Conversational Settings", [arXiv:2601.11049](https://arxiv.org/abs/2601.11049).

## Credits

Models: Llama 3.2 1B (Meta) and Qwen 2.5 1.5B (Alibaba Cloud), run with Ollama. Code: MIT licence.
