from contextlib import nullcontext
from enum import StrEnum
from io import StringIO
from pathlib import Path
from typing import Annotated, NoReturn

import typer
from rich.console import Console

from . import CREDIT, __version__
from .config import CONFIG, EXAMPLE, Settings, load
from .dashboard import dashboard
from .engine import scan as inspect_tree
from .formats import as_json, sarif
from .models import Report, Severity
from .reports import markdown, terminal
from .score import fails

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


def failure(message: str) -> NoReturn:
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


class Format(StrEnum):
    terminal = "terminal"
    json = "json"
    html = "html"
    markdown = "markdown"
    sarif = "sarif"


def render(report: Report, fmt: Format) -> str:
    if fmt == Format.terminal:
        buf = StringIO()
        terminal(report, Console(file=buf, width=110))
        return buf.getvalue()
    return {
        Format.json: as_json,
        Format.html: dashboard,
        Format.markdown: markdown,
        Format.sarif: sarif,
    }[fmt](report)


def save(path: Path, text: str) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def validate_output(
    console: Console, fmt: Format, output: Path | None, bundle: Path | None, pager: bool
) -> None:
    if bundle and (output or pager or fmt != Format.terminal):
        failure("Use --bundle by itself for all export formats.")
    if pager and (fmt != Format.terminal or output or not console.is_terminal):
        failure("The pager requires an interactive terminal report.")


def emit(
    report: Report,
    console: Console,
    fmt: Format,
    output: Path | None,
    bundle: Path | None,
    pager: bool,
) -> None:
    if bundle:
        bundle.mkdir()
        for kind, ext in (
            (Format.json, "json"),
            (Format.html, "html"),
            (Format.markdown, "md"),
            (Format.sarif, "sarif"),
        ):
            save(bundle / ("report." + ext), render(report, kind))
    elif output:
        save(output, render(report, fmt))
    elif fmt == Format.terminal:
        with console.pager() if pager else nullcontext():
            terminal(report, console)
    else:
        typer.echo(render(report, fmt), nl=False)


def exit_status(report: Report, threshold: Severity | None) -> None:
    if any(c.failed for c in report.checks):
        raise typer.Exit(2)
    if fails(report.findings, threshold):
        raise typer.Exit(1)


@app.command()
def scan(
    path: Directory = Path("."),
    fmt: Annotated[
        Format, typer.Option("--format", "-f", help="Select the report format.")
    ] = Format.terminal,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write to a new file.")
    ] = None,
    bundle: Annotated[
        Path | None,
        typer.Option("--bundle", help="Write all four export formats to a new directory."),
    ] = None,
    fail_on: Annotated[
        Severity | None, typer.Option("--fail-on", help="Exit 1 at or above this severity.")
    ] = None,
    offline: Annotated[
        bool,
        typer.Option("--offline/--online", help="Use --online to query PyPI, npm and OSV."),
    ] = True,
    plugin: Annotated[
        list[str] | None,
        typer.Option("--plugin", help="Run a trusted installed analyzer. Repeatable."),
    ] = None,
    defaults: Annotated[
        bool, typer.Option("--defaults", help="Ignore repository policy and run all built-ins.")
    ] = False,
    pager: Annotated[
        bool, typer.Option("--pager", help="Page an interactive terminal report.")
    ] = False,
) -> None:
    """Scan a directory. Only explicit output options create files."""
    settings = Settings() if defaults else policy(path)
    console = Console()
    validate_output(console, fmt, output, bundle, pager)
    try:
        with err.status("Indexing files") if err.is_terminal else nullcontext() as status:
            report = inspect_tree(
                path,
                settings=settings,
                offline=offline,
                extra=plugin,
                progress=(lambda name: status.update("Checking " + name)) if status else None,
            )
        emit(report, console, fmt, output, bundle, pager)
    except FileExistsError:
        failure("Output already exists. Choose a new path.")
    except OSError:
        failure("Cannot read the repository or write the requested output.")
    except ValueError:
        failure("Invalid policy, ignore pattern or plugin. Check analyzer names and paths.")
    exit_status(report, fail_on or settings.fail_on)
