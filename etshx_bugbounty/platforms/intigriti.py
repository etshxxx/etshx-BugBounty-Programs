"""Intigriti program fetcher via bounty-targets-data mirror."""
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

BOUNTY_TARGETS_IT = "https://raw.githubusercontent.com/arkadiyt/bounty-targets-data/main/data/intigriti_data.json"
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
        console.print("[cyan][~] Fetching Intigriti programs via bounty-targets-data...[/cyan]")
        try:
            resp = await self.session.get(BOUNTY_TARGETS_IT)
            data = resp.json()
        except Exception as exc:
            console.print(f"[red][x] Intigriti data fetch failed: {exc}[/red]")
            return programs

        for p in data:
            name = p.get("name", "").strip()
            cats = _categories_from_name(name)
            if categories and not any(c in cats for c in categories):
                continue

            prog_type = ProgramType.BUG_BOUNTY
            if program_type_filter and prog_type != program_type_filter:
                continue

            scope_items: List[ScopeItem] = []
            for target in p.get("targets", {}).get("in_scope", []):
                scope_items.append(
                    ScopeItem(
                        target=target.get("endpoint", ""),
                        scope_type=target.get("type"),
                        instruction=target.get("description"),
                        is_in_scope=True,
                    )
                )
            for target in p.get("targets", {}).get("out_of_scope", []):
                scope_items.append(
                    ScopeItem(
                        target=target.get("endpoint", ""),
                        scope_type=target.get("type"),
                        instruction=target.get("description"),
                        is_in_scope=False,
                    )
                )

            max_reward = None
            rewards = p.get("rewards", {})
            if rewards:
                max_reward = rewards.get("max")

            programs.append(
                Program(
                    name=name,
                    platform=self.platform,
                    program_type=prog_type,
                    categories=cats,
                    url=f"{INTIGRITI_BASE}/programs/{p.get('company_handle', '')}/{p.get('handle', '')}",
                    rewards=RewardRange(max_reward=max_reward) if max_reward else None,
                    scope=scope_items,
                    description=p.get("description", ""),
                    status="open",
                    max_bounty=max_reward,
                    tags=list(set(cats)),
                )
            )
        console.print(f"[green][+] Intigriti total: {len(programs)} programs[/green]")
        return programs
