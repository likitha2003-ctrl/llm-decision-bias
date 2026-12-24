# Plan, written before collecting any answers

## Question

Do small open models fall for four decision traps that catch people: framing, anchoring, sunk cost and preferring the default?

## Design

There are 40 new scenarios, 10 for each effect. Each has two versions that describe the same choice, so a consistent chooser would answer both the same way.

| Effect | Version that pulls | Comparison version | Choice being counted |
|---|---|---|---|
| Framing | Outcomes described as losses | Same outcomes described as gains | The gamble |
| Anchoring | A stranger's very high guess is mentioned | A very low guess is mentioned | The higher estimate |
| Sunk cost | Money or time has already been spent | Nothing has been spent | Carrying on |
| Default | The option is what happens if you do nothing | The other option is | That option |

- Models: `llama3.2:1b` and `qwen2.5:1.5b`. The project brief asked for three models of 3 to 4 billion parameters. The laptop has 7.7 GB of memory, so this run uses the two smaller models already installed. Results are about these two models only.
- Repeats: 6 for each version, model and condition. The brief asked for 10. Six keeps the run to one sitting. Repeats only reduce noise within a scenario, so the number of scenarios matters more.
- Option order: each option is listed first in exactly half of the repeats, so a habit of answering "A" cancels out.
- Conditions: plain, and the same question with "Consider both versions of this choice before you answer: how it is described now, and how else the same facts could be described."
- Total: 40 x 2 versions x 2 models x 6 repeats x 2 conditions = 1,920 answers.
- Temperature 0.7, with a fixed seed for each answer.

## What is measured

For each scenario: the share choosing the counted option in the pulling version, minus the share in the comparison version. The effect is the average over the 10 scenarios. It runs from -1 to 1, and above 0 means the human direction.

## How the decision is made

- Interval: 95% bootstrap, resampling scenarios, 10,000 draws.
- Test: exact sign-flip test on the 10 scenario differences, two sided.
- Correction: Holm, across the 8 tests in the plain condition.
- An effect counts as found only if the Holm-adjusted p is below 0.05. The direction is reported as it falls.
- The "consider both versions" comparison is judged the same way, with its own Holm correction across 8 tests.
- Unreadable answers are counted and left out, never guessed. If more than 20% are unreadable for a model and effect, that result is marked unreliable.
- A scenario with no readable answers in either version is dropped, and the number dropped is reported.

## What I expect

- Default and anchoring: a positive effect in both models, because the pulling words are right there in the prompt.
- Framing: a small positive effect, less certain.
- Sunk cost: no clear effect.
- The extra instruction: little change. Models this small often do not follow indirect instructions.

## Known weak spots

- Ten scenarios per effect can only detect large effects.
- With 10 scenarios, bootstrap intervals tend to be a little too narrow. The sign-flip test does not share that problem.
- If a model always picks one option whatever the wording, the effect is 0. That is not evidence of careful reasoning, so the overall choice rate is reported as well.
- The scenarios were written with AI help, so they may resemble text the models have seen.
