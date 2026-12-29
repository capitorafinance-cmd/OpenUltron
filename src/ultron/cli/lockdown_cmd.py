"""``ultron lockdown``: stop every action, or allow them again, from a terminal."""

from __future__ import annotations

import time

import click

from ultron.security import lockdown


@click.group(invoke_without_command=True)
@click.pass_context
def lockdown_cmd(ctx: click.Context) -> None:
    """Emergency stop for every tool, agent and approval. Shows the state alone."""
    if ctx.invoked_subcommand is None:
        ctx.invoke(status)


@lockdown_cmd.command()
def on() -> None:
    """Stop everything now."""
    lockdown.engage("the terminal")
    click.echo("Lockdown is on. Nothing runs until `ultron lockdown off`.")


@lockdown_cmd.command()
def off() -> None:
    """Allow actions again (asks first)."""
    if not lockdown.active():
        click.echo("Lockdown is already off.")
        return
    click.confirm("Let Ultron act again?", abort=True)
    lockdown.release("the terminal")
    click.echo("Lockdown is off.")


@lockdown_cmd.command()
def status() -> None:
    """Say whether Lockdown is on, who switched it on and when."""
    now = lockdown.state()
    if not now["on"]:
        click.echo("Lockdown is off.")
        return
    when = time.strftime("%d %b %H:%M", time.localtime(now["at"])) if now["at"] else "?"
    click.echo(f"Lockdown is ON since {when}, by {now['by']}.")
