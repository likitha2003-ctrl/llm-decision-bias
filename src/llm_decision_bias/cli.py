"""Command line: decision-bias run | analyse"""

from pathlib import Path

import typer

from .analyse import analyse as run_analysis
from .run import ANSWERS, MODELS, REPEATS
from .run import run as run_questions
from .scenarios import load_scenarios

app = typer.Typer(help="Do small open models fall for human decision traps?")


@app.command()
def run(models: str = ",".join(MODELS), repeats: int = REPEATS) -> None:
    """Collect answers from Ollama. Safe to stop and start again."""
    new = run_questions(load_scenarios(), models.split(","), repeats)
    typer.echo(f"{new} new answers in {ANSWERS}")


@app.command()
def analyse(out: Path = Path("results")) -> None:
    """Write the tables and the chart."""
    main, instruction = run_analysis(ANSWERS, out)
    typer.echo(main.round(3).to_string(index=False))
    typer.echo(instruction.round(3).to_string(index=False))


if __name__ == "__main__":
    app()
