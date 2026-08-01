"""Intigriti program fetcher (public API)."""
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

INTIGRITI_API = "https://app.intigriti.com/api/programs"
INTIGRITI_BASE = "https://app.intigriti.com"


def _categories_from_name(name: str) -> List[str]:
    tags = []
    lowered = name.lower()
    keyword_map = {
        "crypto": ["crypto", "blockchain", "bitcoin", "ethereum", "nft"],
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


class IntigritiFetcher:
    platform = Platform.INTIGRITI

    def __init__(self, session: AsyncSession):
        self.session = session

    async def fetch(self, program_type_filter: Optional[ProgramType] = None, categories: Optional[List[str]] = None) -> List[Program]:
        programs: List[Program] = []
        page = 1
        per_page = 50
        console.print("[cyan][~] Fetching Intigriti programs...[/cyan]")
        while True:
            url = f"{INTIGRITI_API}?page={page}&limit={per_page}"
            try:
                resp = await self.session.get(url)
                data = resp.json()
            except Exception as exc:
                console.print(f"[red][x] Intigriti fetch error page {page}: {exc}[/red]")
                break

            items = data if isinstance(data, list) else data.get("data", [])
            if not items:
                break

            for item in items:
                info = item if isinstance(item, dict) else item.get("program", {})
                name = info.get("name", "")
                cats = _categories_from_name(name)
                if categories and not any(c in cats for c in categories):
                    continue

                prog_type = ProgramType.BUG_BOUNTY
                if info.get("type", "").lower() == "vdp":
                    prog_type = ProgramType.VDP
                if program_type_filter and prog_type != program_type_filter:
                    continue

                min_bounty = info.get("minBounty")
                max_bounty = info.get("maxBounty")
                rewards = None
                if min_bounty or max_bounty:
                    rewards = RewardRange(min_reward=min_bounty, max_reward=max_bounty)

                scope_items: List[ScopeItem] = []
                for target in info.get("targets", []):
                    scope_items.append(
                        ScopeItem(
                            target=target.get("endpoint", ""),
                            scope_type=target.get("type"),
                            instruction=target.get("description"),
                            is_in_scope=target.get("inScope", True),
                        )
                    )

                status = "open" if info.get("status", "").lower() in ("open", "active") else "closed"

                programs.append(
                    Program(
                        name=name,
                        platform=self.platform,
                        program_type=prog_type,
                        categories=cats,
                        url=f"{INTIGRITI_BASE}{info.get('url', '')}" if info.get("url") else f"{INTIGRITI_BASE}/programs/{info.get('handle', '')}",
                        rewards=rewards,
                        scope=scope_items,
                        description=info.get("description", ""),
                        status=status,
                        min_bounty=min_bounty,
                        max_bounty=max_bounty,
                        tags=list(set(cats + info.get("tags", []))),
                    )
                )

            console.print(f"[green][+] Intigriti: fetched page {page}...[/green]")
            if len(items) < per_page:
                break
            page += 1

        console.print(f"[green][+] Intigriti total: {len(programs)} programs[/green]")
        return programs
