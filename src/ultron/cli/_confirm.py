"""The yes/no question the CLI asks before a yellow or red tool runs."""

from __future__ import annotations

import sys

import click


def confirm_on_terminal(prompt: str) -> bool:
    """Ask at the terminal. With nobody there (a pipe, cron), the answer is no."""
    if sys.stdin is None or not sys.stdin.isatty():
        click.echo(f"Not run, nobody to ask: {prompt}", err=True)
        return False
    return click.confirm(f"\n{prompt}", default=False, err=True)


__all__ = ["confirm_on_terminal"]
