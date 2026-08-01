"""Bugcrowd program fetcher (public programs table)."""
import json
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

BUGCROWD_API = "https://bugcrowd.com/programs.json"
BUGCROWD_BASE = "https://bugcrowd.com"


def _categories_from_name(name: str) -> List[str]:
    tags = []
    lowered = name.lower()
    keyword_map = {
        "crypto": ["crypto", "blockchain", "bitcoin", "ethereum", "defi"],
        "fintech": ["bank", "finance", "pay", "money", "card", "wallet", "invest"],
        "healthcare": ["health", "med", "care", "clinic", "pharma"],
        "education": ["edu", "learn", "course", "school", "university", "academy"],
        "ecommerce": ["shop", "store", "market", "buy", "sell", "retail"],
        "saas": ["cloud", "saas", "platform", "software"],
        "gaming": ["game", "play", "esport", "casino"],
        "travel": ["travel", "hotel", "flight", "trip", "booking"],
        "government": ["gov", "public", "state", "municipal"],
        "iot": ["iot", "device", "hardware", "smart", "automation"],
        "social_media": ["social", "dating", "community", "network"],
        "automotive": ["car", "auto", "vehicle", "transport"],
        "telecommunications": ["telco", "telecom", "mobile", "isp"],
        "energy": ["energy", "solar", "oil", "gas", "power"],
    }
    for cat, keywords in keyword_map.items():
        if any(k in lowered for k in keywords):
            tags.append(cat)
    if not tags:
        tags.append("other")
    return tags


class BugcrowdFetcher:
    platform = Platform.BUGCROWD

    def __init__(self, session: AsyncSession):
        self.session = session

    async def fetch(self, program_type_filter: Optional[ProgramType] = None, categories: Optional[List[str]] = None) -> List[Program]:
        programs: List[Program] = []
        page = 1
        total = 0
        console.print("[cyan][~] Fetching Bugcrowd programs...[/cyan]")
        while True:
            url = f"{BUGCROWD_API}?page[]={page}&sort[]=promoted-desc"
            try:
                resp = await self.session.get(url)
                data = resp.json()
            except Exception as exc:
                console.print(f"[red][x] Bugcrowd fetch error page {page}: {exc}[/red]")
                break

            program_items = data.get("programs", [])
            if not program_items:
                break

            meta = data.get("meta", {})
            total_pages = meta.get("totalPages", page)

            for item in program_items:
                attrs = item.get("program", {})
                name = attrs.get("name", "")
                cats = _categories_from_name(name)
                if categories and not any(c in cats for c in categories):
                    continue

                prog_type_str = attrs.get("program_type", "")
                prog_type = ProgramType.BUG_BOUNTY if "bug_bounty" in prog_type_str else ProgramType.VDP
                if program_type_filter and prog_type != program_type_filter:
                    continue

                min_bounty = attrs.get("min_rewards", 0)
                max_bounty = attrs.get("max_rewards", 0)
                rewards = RewardRange(min_reward=min_bounty if min_bounty else None, max_reward=max_bounty if max_bounty else None)

                scope_items: List[ScopeItem] = []
                in_scope = attrs.get("in_scope_targets", [])
                for target in in_scope:
                    scope_items.append(
                        ScopeItem(
                            target=target.get("name", ""),
                            scope_type=target.get("category"),
                            instruction=target.get("description"),
                            is_in_scope=True,
                        )
                    )
                out_scope = attrs.get("out_of_scope_targets", [])
                for target in out_scope:
                    scope_items.append(
                        ScopeItem(
                            target=target.get("name", ""),
                            scope_type=target.get("category"),
                            instruction=target.get("description"),
                            is_in_scope=False,
                        )
                    )

                status = "open" if attrs.get("accepting_submissions", True) else "closed"
                safe_harbor = "full" if attrs.get("safe_harbor", False) else "none"

                programs.append(
                    Program(
                        name=name,
                        platform=self.platform,
                        program_type=prog_type,
                        categories=cats,
                        url=f"{BUGCROWD_BASE}{attrs.get('program_url', '')}",
                        rewards=rewards,
                        scope=scope_items,
                        description=attrs.get("brief", ""),
                        status=status,
                        min_bounty=min_bounty if min_bounty else None,
                        max_bounty=max_bounty if max_bounty else None,
                        safe_harbor=safe_harbor,
                        tags=list(set(cats + attrs.get("tags", []))),
                    )
                )

            total += len(program_items)
            console.print(f"[green][+] Bugcrowd: fetched {total} programs so far...[/green]")
            if page >= total_pages:
                break
            page += 1

        console.print(f"[green][+] Bugcrowd total: {len(programs)} programs[/green]")
        return programs
