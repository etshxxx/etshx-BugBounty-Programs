"""Core engine that orchestrates platform fetchers, filtering, and output."""
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import httpx
from rich.console import Console
from rich.table import Table

from etshx_bugbounty.models import Platform, Program, ProgramType
from etshx_bugbounty.platforms.bugcrowd import BugcrowdFetcher
from etshx_bugbounty.platforms.external import ExternalFetcher
from etshx_bugbounty.platforms.hackerone import HackerOneFetcher
from etshx_bugbounty.platforms.intigriti import IntigritiFetcher
from etshx_bugbounty.platforms.yeswehack import YesWeHackFetcher
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

PLATFORMS = {
    Platform.HACKERONE: HackerOneFetcher,
    Platform.BUGCROWD: BugcrowdFetcher,
    Platform.INTIGRITI: IntigritiFetcher,
    Platform.YESWEHACK: YesWeHackFetcher,
    Platform.EXTERNAL: ExternalFetcher,
}


class BugBountyEngine:
    def __init__(self, session: Optional[AsyncSession] = None):
        self.session = session or AsyncSession()

    async def run(
        self,
        platforms: Optional[List[Platform]] = None,
        program_type: Optional[ProgramType] = None,
        categories: Optional[List[str]] = None,
        min_bounty: Optional[int] = None,
        max_bounty: Optional[int] = None,
        keyword: Optional[str] = None,
        open_only: bool = True,
    ) -> List[Program]:
        if not platforms:
            platforms = list(PLATFORMS.keys())

        tasks = []
        for p in platforms:
            fetcher_cls = PLATFORMS.get(p)
            if not fetcher_cls:
                continue
            fetcher = fetcher_cls(self.session)
            tasks.append(fetcher.fetch(program_type_filter=program_type, categories=categories))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        programs: List[Program] = []
        for res in results:
            if isinstance(res, Exception):
                console.print(f"[red][x] Platform fetch failed: {res}[/red]")
                continue
            programs.extend(res)

        # Post-filter
        filtered: List[Program] = []
        for pr in programs:
            if open_only and pr.status.lower() != "open":
                continue
            if min_bounty is not None:
                if pr.min_bounty is None or pr.min_bounty < min_bounty:
                    continue
            if max_bounty is not None:
                if pr.max_bounty is None or pr.max_bounty > max_bounty:
                    continue
            if keyword and keyword.lower() not in pr.name.lower():
                continue
            filtered.append(pr)

        return filtered

    async def close(self):
        await self.session.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()
