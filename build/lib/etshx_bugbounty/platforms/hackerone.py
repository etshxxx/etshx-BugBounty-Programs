"""HackerOne program fetcher (Directory API + public disclosure)."""
import asyncio
from typing import List, Optional

from rich.console import Console

from etshx_bugbounty.models import Platform, Program, ProgramType, RewardRange, ScopeItem
from etshx_bugbounty.utils.session import AsyncSession

console = Console(stderr=True)

HACKERONE_API = "https://hackerone.com/programs/search"
HACKERONE_SCOPE_API = "https://hackerone.com/{slug}/structured_scopes"
GRAPHQL_URL = "https://hackerone.com/graphql"

GRAPHQL_QUERY = """
query DirectoryQuery($where: FiltersTeamFilterInput, $count: Int, $cursor: String) {
  teams(first: $count, after: $cursor, filter: $where) {
    pageInfo {
      hasNextPage
      endCursor
    }
    edges {
      node {
        id
        handle
        name
        state
        url
        offers_bounties
        policy
        starts_onboarding_at
        started_accepting_at
        submission_state
        triage_active
        allows_bounty_splitting
        min_bounty
        max_bounty
        structured_scopes(first: 100) {
          edges {
            node {
              asset_identifier
              asset_type
              instruction
              eligible_for_bounty
              eligible_for_submission
            }
          }
        }
        bountyTable {
          id
          low_range
          high_range
        }
        response_efficiency_percentage
      }
    }
  }
}
"""


def _map_type(node: dict) -> ProgramType:
    offers = node.get("offers_bounties", False)
    state = node.get("submission_state", "")
    if offers and state == "open":
        return ProgramType.BUG_BOUNTY
    if not offers and state == "open":
        return ProgramType.VDP
    return ProgramType.BOTH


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
        cursor: Optional[str] = None
        total = 0
        console.print("[cyan][~] Fetching HackerOne programs via GraphQL...[/cyan]")
        while True:
            payload = {
                "operationName": "DirectoryQuery",
                "query": GRAPHQL_QUERY,
                "variables": {
                    "count": 50,
                    "cursor": cursor,
                    "where": {"disclosure_active": False, "state": "public_mode"},
                },
            }
            try:
                resp = await self.session.post(GRAPHQL_URL, json=payload)
                data = resp.json()
            except Exception as exc:
                console.print(f"[red][x] HackerOne GraphQL error: {exc}[/red]")
                break

            teams_data = data.get("data", {}).get("teams", {}) if data else {}
            edges = teams_data.get("edges", [])
            if not edges:
                break

            for edge in edges:
                node = edge.get("node", {})
                prog_type = _map_type(node)
                if program_type_filter and prog_type != program_type_filter:
                    continue
                cats = _categories_from_name(node.get("name", ""))
                if categories and not any(c in cats for c in categories):
                    continue

                rewards = None
                bt = node.get("bountyTable")
                if bt:
                    rewards = RewardRange(min_reward=bt.get("low_range"), max_reward=bt.get("high_range"))

                scope_items: List[ScopeItem] = []
                for sedge in node.get("structured_scopes", {}).get("edges", []):
                    snode = sedge.get("node", {})
                    scope_items.append(
                        ScopeItem(
                            target=snode.get("asset_identifier", ""),
                            scope_type=snode.get("asset_type"),
                            instruction=snode.get("instruction"),
                            is_in_scope=snode.get("eligible_for_submission", True),
                        )
                    )

                programs.append(
                    Program(
                        name=node.get("name", ""),
                        platform=self.platform,
                        program_type=prog_type,
                        categories=cats,
                        url=f"https://hackerone.com/{node.get('handle', '')}",
                        rewards=rewards,
                        scope=scope_items,
                        description=node.get("policy", "")[:500] if node.get("policy") else None,
                        status=node.get("submission_state", "open"),
                        min_bounty=node.get("min_bounty"),
                        max_bounty=node.get("max_bounty"),
                        response_efficiency=node.get("response_efficiency_percentage"),
                        tags=list(set(cats)),
                    )
                )
            total += len(edges)
            console.print(f"[green][+] HackerOne: fetched {total} programs so far...[/green]")
            page_info = teams_data.get("pageInfo", {})
            if not page_info.get("hasNextPage"):
                break
            cursor = page_info.get("endCursor")
        console.print(f"[green][+] HackerOne total: {len(programs)} programs[/green]")
        return programs
