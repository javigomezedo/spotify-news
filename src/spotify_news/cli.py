from __future__ import annotations

import typer

from .services.ingest import run_ingest
from .services.emailer import send_email_if_any
from .scheduler import run_scheduler

app = typer.Typer(help="Spotify News – check artists and email daily digest")


@app.command()
def run_once():
    """Run a single ingest cycle and send email if there are new items."""
    digest, counters = run_ingest()
    sent = send_email_if_any(digest)
    typer.echo(
        f"Ingest done. albums={counters['albums']} tracks={counters['tracks']} email_sent={sent}"
    )


@app.command()
def schedule():
    """Start the daily scheduler (blocking)."""
    run_scheduler()


def main():
    app()


if __name__ == "__main__":  # pragma: no cover
    main()
