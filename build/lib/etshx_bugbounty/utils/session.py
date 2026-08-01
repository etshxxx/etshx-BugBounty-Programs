"""Async HTTP session with retries, custom headers, and rate-limit handling."""
import asyncio
from typing import Any, Optional

import httpx
from rich.console import Console

console = Console(stderr=True)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]


class AsyncSession:
    def __init__(self, timeout: float = 30.0, max_retries: int = 3, proxy: Optional[str] = None):
        limits = httpx.Limits(max_connections=50, max_keepalive_connections=20)
        transport = httpx.AsyncHTTPTransport(limits=limits, retries=max_retries, proxy=proxy)
        self.client = httpx.AsyncClient(
            transport=transport,
            timeout=httpx.Timeout(timeout),
            headers={"User-Agent": USER_AGENTS[0], "Accept": "application/json, text/html"},
            http2=True,
            follow_redirects=True,
        )
        self._semaphore = asyncio.Semaphore(15)

    async def get(self, url: str, **kwargs) -> httpx.Response:
        async with self._semaphore:
            try:
                resp = await self.client.get(url, **kwargs)
                if resp.status_code in (429, 503):
                    backoff = float(resp.headers.get("Retry-After", 2))
                    console.print(f"[yellow][!] Rate limited on {url}, sleeping {backoff}s[/yellow]")
                    await asyncio.sleep(backoff)
                    resp = await self.client.get(url, **kwargs)
                return resp
            except Exception as exc:
                console.print(f"[red][x] Request failed: {url} — {exc}[/red]")
                raise

    async def post(self, url: str, **kwargs) -> httpx.Response:
        async with self._semaphore:
            return await self.client.post(url, **kwargs)

    async def close(self):
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()
