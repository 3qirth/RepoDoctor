from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

from . import CREDIT, __version__
from .config import CONFIG, EXAMPLE, Settings, load

app = typer.Typer(
    no_args_is_help=True,
    help="Inspect repository health without running project code.",
    pretty_exceptions_enable=False,
)
err = Console(stderr=True)
Directory = Annotated[
    Path,
    typer.Argument(
        exists=True, file_okay=False, resolve_path=True, help="Repository directory."
    ),
]


def failure(message: str) -> None:
    err.print("Error: " + message, style="red", markup=False)
    raise typer.Exit(2)


def policy(root: Path) -> Settings:
    try:
        return load(root)
    except (OSError, ValueError):
        failure(f"Cannot read {CONFIG}. Check permissions, syntax and supported settings.")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: Annotated[
        bool, typer.Option("--version", help="Print the installed version.")
    ] = False,
) -> None:
    if version:
        typer.echo(f"RepoDoctor {__version__} · {CREDIT}")
        raise typer.Exit()
    if not ctx.invoked_subcommand:
        typer.echo(ctx.get_help())


@app.command()
def init(path: Directory = Path(".")) -> None:
    """Write an example policy. Existing files are preserved."""
    try:
        with (path / CONFIG).open("x", encoding="utf-8") as file:
            file.write(EXAMPLE)
    except FileExistsError:
        failure(f"{CONFIG} already exists.")
    except OSError:
        failure("Cannot create the configuration file.")
    typer.echo(f"Created {CONFIG}")


@app.command()
def config(path: Directory = Path(".")) -> None:
    """Show the effective policy as JSON."""
    typer.echo(policy(path).model_dump_json(indent=2))
