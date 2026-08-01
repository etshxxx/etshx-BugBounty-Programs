"""External / independent bug bounty program lists + dork generator."""
import json
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

EXTERNAL_SOURCES = [
    "https://raw.githubusercontent.com/projectdiscovery/public-bugbounty-programs/master/chaos-bugbounty-list.json",
    # Fallback: trickest daily bugbounty refresh (aggregate CSV/JSON not guaranteed, relying on chaos list)
]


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


class ExternalFetcher:
    platform = Platform.EXTERNAL

    def __init__(self, session: AsyncSession):
        self.session = session

    async def fetch(self, program_type_filter: Optional[ProgramType] = None, categories: Optional[List[str]] = None) -> List[Program]:
        programs: List[Program] = []
        console.print("[cyan][~] Fetching external / independent bug bounty lists...[/cyan]")

        for src in EXTERNAL_SOURCES:
            try:
                resp = await self.session.get(src)
                data = resp.json()
            except Exception as exc:
                console.print(f"[yellow][!] Could not fetch {src}: {exc}[/yellow]")
                continue

            # chaos format: {"programs": [{"name":"...","url":"...","bounty":true,"domains":["..."],"program_type":"..."}]}
            prog_list = data.get("programs", [])
            for p in prog_list:
                name = p.get("name", "")
                cats = _categories_from_name(name)
                if categories and not any(c in cats for c in categories):
                    continue

                has_bounty = p.get("bounty", False)
                ptype_str = p.get("program_type", "")
                if has_bounty:
                    prog_type = ProgramType.BUG_BOUNTY
                elif "vdp" in ptype_str.lower():
                    prog_type = ProgramType.VDP
                else:
                    prog_type = ProgramType.BOTH
                if program_type_filter and prog_type != program_type_filter:
                    continue

                scope_items: List[ScopeItem] = []
                for d in p.get("domains", []):
                    scope_items.append(ScopeItem(target=d))

                programs.append(
                    Program(
                        name=name,
                        platform=self.platform,
                        program_type=prog_type,
                        categories=cats,
                        url=p.get("url", f"https://{p['domains'][0]}") if p.get("domains") else "",
                        scope=scope_items,
                        tags=list(set(cats)),
                        status="open",
                    )
                )
        console.print(f"[green][+] External total: {len(programs)} programs[/green]")
        return programs
