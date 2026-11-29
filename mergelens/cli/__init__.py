"""Typer front end for ranking and toy reports."""

import json
from pathlib import Path

from mergelens.rank import RankError, RankReport, rank_repository

_ADVISORY = "Ranking is advisory. No tests are skipped. Unselected tests are not marked safe."


def format_rank(report: RankReport, output_format: str) -> str:
    if output_format == "json":
        payload = {
            "base": report.base_commit,
            "head": report.head_commit,
            "ranker": report.ranker,
            "advisory": _ADVISORY,
            "tests": [
                {"test_id": test_id, "score": score, "reasons": reasons}
                for test_id, score, reasons in report.tests
            ],
        }
        return json.dumps(payload, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    if output_format != "text":
        raise RankError(f"Unknown output format {output_format!r}. Choose text or json.")

    lines = [f"Base {report.base_commit}", f"Head {report.head_commit}", f"Ranker {report.ranker}",
             "", _ADVISORY, ""]
    for index, (test_id, score, reasons) in enumerate(report.tests, 1):
        lines.append(f"{index}. {test_id} (score {score:g}) - {', '.join(reasons)}")
    return "\n".join(lines) + "\n"


def create_app():
    import typer

    app = typer.Typer(no_args_is_help=True)

    @app.callback()
    def cli() -> None:
        """MergeLens test ranking and reporting tools."""

    @app.command("rank")
    def rank_command(
        repository: Path = typer.Option(..., "--repo", help="Local Git repository or bare Git directory."),
        base: str = typer.Option(..., "--base", help="Revision with saved coverage and test history."),
        head: str = typer.Option(..., "--head", help="Revision to compare with the base."),
        ranker: str = typer.Option("coverage-based", "--ranker", help="coverage-based, changed-file, or random."),
        output_format: str = typer.Option("text", "--format", help="text or json."),
        stored_data: Path | None = typer.Option(None, "--stored-data", help="Saved case directory."),
        analysis_fixture: list[str] | None = typer.Option(
            None, "--analysis-fixture", help="Repository-relative unchanged Python grammar fixture. Repeat for each file.",
        ),
    ) -> None:
        """Order every stored test for a Git change."""
        try:
            report = rank_repository(
                repository, base, head, ranker_name=ranker, stored_data=stored_data,
                analysis_fixtures=tuple(analysis_fixture or ()),
            )
            output = format_rank(report, output_format)
        except RankError as error:
            typer.echo(str(error), err=True)
            raise typer.Exit(code=2) from error
        typer.echo(output, nl=False)

    @app.command("report")
    def report_command(
        run_id: str = typer.Option(..., "--run-id", help="ID of a completed toy benchmark run."),
    ) -> None:
        """Write a fresh Markdown and JSON report for a saved toy run."""
        from mergelens.bench.toy import RUNS
        from mergelens.report.toy import ReportError, write_saved_report

        try:
            directory = write_saved_report(run_id, runs_dir=RUNS, reports_dir=RUNS.with_name("toy-reports"))
        except ReportError as error:
            typer.echo(str(error), err=True)
            raise typer.Exit(code=2) from error
        typer.echo(str(directory))

    return app


def main() -> None:
    try:
        app = create_app()
    except ModuleNotFoundError as error:
        if error.name != "typer":
            raise
        raise SystemExit("The MergeLens CLI requires the locked Typer dependency.") from None
    app()
