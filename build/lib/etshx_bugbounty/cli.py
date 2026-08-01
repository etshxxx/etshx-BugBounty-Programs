#!/usr/bin/env python3
"""Professional CLI for etshx-BugBounty-Programs."""
import asyncio
import json
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from etshx_bugbounty.engine import BugBountyEngine
from etshx_bugbounty.models import Platform, ProgramType
from etshx_bugbounty.platforms.dorks import generate_dorks
from etshx_bugbounty.utils.session import AsyncSession

app = typer.Typer(
    name="etshx-bugbounty",
    help="Deep-searching Bug Bounty Program aggregator by etshx",
    rich_markup_mode="rich",
    add_completion=False,
)
console = Console(stderr=True)

PLATFORM_CHOICES = [p.value for p in Platform]
TYPE_CHOICES = [t.value for t in ProgramType]
CATEGORY_LIST = [
    "saas", "fintech", "healthcare", "education", "government",
    "ecommerce", "social_media", "gaming", "travel", "crypto",
    "iot", "automotive", "telecommunications", "energy", "other"
]


def _print_banner():
    banner = """
    ===========================================
       etshx-BugBounty-Programs v1.0.0
    Deep-Search Bug Bounty Program Aggregator
    ===========================================
    """
    console.print(Panel(Text(banner, style="bold cyan"), border_style="cyan"))


def _render_table(programs: List[dict]):
    table = Table(title=f"Bug Bounty Programs ({len(programs)} results)", show_lines=True)
    table.add_column("#", style="dim")
    table.add_column("Name", style="bold green")
    table.add_column("Platform", style="cyan")
    table.add_column("Type", style="magenta")
    table.add_column("Categories", style="yellow")
    table.add_column("Min $", justify="right", style="green")
    table.add_column("Max $", justify="right", style="green")
    table.add_column("URL", style="blue")
    for idx, p in enumerate(programs, 1):
        table.add_row(
            str(idx),
            p.get("name", ""),
            p.get("platform", ""),
            p.get("program_type", "").replace("_", " "),
            ", ".join(p.get("categories", [])) or "-",
            str(p.get("min_bounty", "-")) if p.get("min_bounty") else "-",
            str(p.get("max_bounty", "-")) if p.get("max_bounty") else "-",
            p.get("url", ""),
        )
    console.print(table)


@app.command()
def search(
    platforms: Optional[List[str]] = typer.Option(
        None,
        "--platform",
        "-p",
        help="Platforms to include. Repeatable. Choices: hackerone, bugcrowd, intigriti, external",
    ),
    program_type: Optional[str] = typer.Option(
        None,
        "--type",
        "-t",
        help="Program type filter: bug_bounty, vdp, both",
    ),
    categories: Optional[List[str]] = typer.Option(
        None,
        "--category",
        "-c",
        help=f"Industry category filters. Repeatable. Choices: {', '.join(CATEGORY_LIST)}",
    ),
    min_bounty: Optional[int] = typer.Option(
        None,
        "--min-bounty",
        help="Minimum bounty amount (USD).",
    ),
    max_bounty: Optional[int] = typer.Option(
        None,
        "--max-bounty",
        help="Maximum bounty amount (USD).",
    ),
    keyword: Optional[str] = typer.Option(
        None,
        "--keyword",
        "-k",
        help="Keyword filter on program name.",
    ),
    all_status: bool = typer.Option(
        False,
        "--all-status",
        help="Include paused/closed programs too.",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Write JSON results to file.",
        dir_okay=False,
    ),
    proxy: Optional[str] = typer.Option(
        None,
        "--proxy",
        help="HTTP/S Proxy URL (e.g., http://127.0.0.1:8080)",
    ),
):
    """Deep-search bug bounty programs across platforms."""
    _print_banner()

    selected_platforms = None
    if platforms:
        selected_platforms = [Platform(p) for p in platforms]
    selected_type = ProgramType(program_type) if program_type else None
    selected_cats = categories

    async def _run():
        async with AsyncSession(proxy=proxy) as session:
            engine = BugBountyEngine(session)
            results = await engine.run(
                platforms=selected_platforms,
                program_type=selected_type,
                categories=selected_cats,
                min_bounty=min_bounty,
                max_bounty=max_bounty,
                keyword=keyword,
                open_only=not all_status,
            )
            return results

    programs = asyncio.run(_run())

    if not programs:
        console.print("[yellow][!] No programs matched your filters.[/yellow]")
        raise typer.Exit(0)

    serializable = [p.model_dump(exclude_none=True, mode="json") for p in programs]
    _render_table(serializable)

    if output:
        with open(output, "w", encoding="utf-8") as fh:
            json.dump(serializable, fh, indent=2, ensure_ascii=False)
        console.print(f"[green][+] Results saved to {output}[/green]")


@app.command()
def dorks(
    domain: str = typer.Argument(..., help="Target domain (e.g., example.com)"),
    category: Optional[List[str]] = typer.Option(
        None,
        "--category",
        help="Dork categories. Repeatable.",
    ),
    output: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Write dorks to file.",
        dir_okay=False,
    ),
):
    """Generate Google dorks for bug bounty reconnaissance."""
    _print_banner()
    result = generate_dorks(domain, category)
    for cat, dorks_list in result.items():
        console.print(Panel.fit(f"[bold]{cat}[/bold]", style="cyan"))
        for d in dorks_list:
            console.print(f"  {d}")
        console.print("")

    if output:
        with open(output, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
        console.print(f"[green][+] Dorks saved to {output}[/green]")


@app.command()
def list_filters():
    """Show available platform/type/category choices."""
    _print_banner()
    table = Table(title="Available Filters")
    table.add_column("Filter")
    table.add_column("Choices")
    table.add_row("Platform", ", ".join(PLATFORM_CHOICES))
    table.add_row("Program Type", ", ".join(TYPE_CHOICES))
    table.add_row("Categories", ", ".join(CATEGORY_LIST))
    console.print(table)


def main():
    app()


if __name__ == "__main__":
    app()
