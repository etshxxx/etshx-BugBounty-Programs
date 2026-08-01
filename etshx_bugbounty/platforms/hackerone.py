"""HackerOne program fetcher via bounty-targets-data mirror."""
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

BOUNTY_TARGETS_H1 = "https://raw.githubusercontent.com/arkadiyt/bounty-targets-data/main/data/hackerone_data.json"


def _categories_from_name(name: str) -> List[str]:
    tags = []
    lowered = name.lower()
    keyword_map = {
        "crypto": ["crypto", "blockchain", "bitcoin", "ethereum"],
        "fintech": ["bank", "finance", "pay", "money", "card", "wallet"],
        "healthcare": ["health", "med", "care", " pharma"],
        "education": ["edu", "learn", "course", "school", "university"],
        "ecommerce": ["shop", "store", "market", "buy", "sell"],
        "saas": ["cloud", "saas", "platform"],
        "gaming": ["game", "play", "esport"],
        "travel": ["travel", "hotel", "flight", "trip"],
        "government": ["gov", "public", "state"],
        "iot": ["iot", "device", "hardware", "smart"],
    }
    for cat, keywords in keyword_map.items():
        if any(k in lowered for k in keywords):
            tags.append(cat)
    if not tags:
        tags.append("other")
    return tags


class HackerOneFetcher:
    platform = Platform.HACKERONE

    def __init__(self, session: AsyncSession):
        self.session = session

    async def fetch(self, program_type_filter: Optional[ProgramType] = None, categories: Optional[List[str]] = None) -> List[Program]:
        programs: List[Program] = []
        console.print("[cyan][~] Fetching HackerOne programs via bounty-targets-data...[/cyan]")
        try:
            resp = await self.session.get(BOUNTY_TARGETS_H1)
            data = resp.json()
        except Exception as exc:
            console.print(f"[red][x] HackerOne data fetch failed: {exc}[/red]")
            return programs

        for p in data:
            name = p.get("name", "")
            cats = _categories_from_name(name)
            if categories and not any(c in cats for c in categories):
                continue

            offers = p.get("offers_bounties", False)
            state = p.get("submission_state", "").lower()
            prog_type = ProgramType.BUG_BOUNTY if offers else ProgramType.VDP
            if program_type_filter and prog_type != program_type_filter:
                continue

            scope_items: List[ScopeItem] = []
            for target in p.get("targets", {}).get("in_scope", []):
                scope_items.append(
                    ScopeItem(
                        target=target.get("target", ""),
                        scope_type=target.get("type"),
                        instruction=target.get("instruction"),
                        is_in_scope=True,
                    )
                )
            for target in p.get("targets", {}).get("out_of_scope", []):
                scope_items.append(
                    ScopeItem(
                        target=target.get("target", ""),
                        scope_type=target.get("type"),
                        instruction=target.get("instruction"),
                        is_in_scope=False,
                    )
                )

            min_b = p.get("min_bounty")
            max_b = p.get("max_bounty")
            rewards = None
            if min_b or max_b:
                rewards = RewardRange(min_reward=min_b, max_reward=max_b)

            programs.append(
                Program(
                    name=name,
                    platform=self.platform,
                    program_type=prog_type,
                    categories=cats,
                    url=f"https://hackerone.com/{p.get('handle', '')}",
                    rewards=rewards,
                    scope=scope_items,
                    description=p.get("policy", "")[:500] if p.get("policy") else None,
                    status="open" if state == "open" else state,
                    min_bounty=min_b,
                    max_bounty=max_b,
                    response_efficiency=p.get("response_efficiency_percentage"),
                    tags=list(set(cats)),
                )
            )
        console.print(f"[green][+] HackerOne total: {len(programs)} programs[/green]")
        return programs
