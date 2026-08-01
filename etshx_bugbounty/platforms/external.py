"""External / independent bug bounty program lists + dork generator."""
import json
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

EXTERNAL_SOURCES = [
    "https://chaos-data.projectdiscovery.io/index.json",
    # Fallback: we rely on chaos index as authoritative external program list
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

            # chaos-data index.json format: flat array of objects
            items = data if isinstance(data, list) else data.get("programs", [])
            for item in items:
                name = item.get("name", "")
                cats = _categories_from_name(name)
                if categories and not any(c in cats for c in categories):
                    continue

                has_bounty = item.get("bounty", False)
                platform_str = item.get("platform", "").lower()
                if has_bounty:
                    prog_type = ProgramType.BUG_BOUNTY
                else:
                    prog_type = ProgramType.VDP
                if program_type_filter and prog_type != program_type_filter:
                    continue

                scope_items: List[ScopeItem] = []
                # We do not unzip here to keep speed; domain can be derived from program_url if needed
                # But we can try to fetch the zip asynchronously and extract domains (optional enhancement)
                # For now, leave scope empty or fetch zip in background if time allows
                program_url = item.get("program_url", "")
                zip_url = item.get("URL", "")
                # Try to add program_url host as a scope target if it looks like a domain
                if program_url and program_url.startswith("http"):
                    from urllib.parse import urlparse
                    parsed = urlparse(program_url)
                    if parsed.hostname and "." in parsed.hostname:
                        scope_items.append(ScopeItem(target=parsed.hostname))

                programs.append(
                    Program(
                        name=name,
                        platform=self.platform,
                        program_type=prog_type,
                        categories=cats,
                        url=program_url or (zip_url.replace(".zip", "").replace("https://chaos-data.projectdiscovery.io/", "https://") if zip_url else ""),
                        scope=scope_items,
                        tags=list(set(cats + ([platform_str] if platform_str else []))),
                        status="open",
                    )
                )
        console.print(f"[green][+] External total: {len(programs)} programs[/green]")
        return programs
