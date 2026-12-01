"""Shared HTTP plumbing for scholarly sources: one request at a time per source,
a minimum interval between requests, and retries with backoff on 429 / 5xx."""
import asyncio
import time
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings
from app.schemas import Paper


class SourceError(Exception):
    pass


class Source:
    name: str = "base"
    min_interval_s: float = 0.1  # 10 req/s by default
    max_retries: int = 2

    def __init__(self) -> None:
        self._lock: Optional[asyncio.Lock] = None
        self._last = 0.0

    @property
    def lock(self) -> asyncio.Lock:
        if self._lock is None:
            self._lock = asyncio.Lock()
        return self._lock

    @property
    def user_agent(self) -> str:
        ua = "ResearchHub/0.1 (student research assistant)"
        if settings.contact_email:
            ua += f" (mailto:{settings.contact_email})"
        return ua

    async def get_json(self, client: httpx.AsyncClient, url: str, params: Optional[Dict[str, Any]] = None,
                       headers: Optional[Dict[str, str]] = None) -> Any:
        hdrs = {"User-Agent": self.user_agent, "Accept": "application/json"}
        hdrs.update(headers or {})
        async with self.lock:  # one request at a time per source
            for attempt in range(self.max_retries + 1):
                wait = self.min_interval_s - (time.monotonic() - self._last)
                if wait > 0:
                    await asyncio.sleep(wait)
                self._last = time.monotonic()
                try:
                    resp = await client.get(url, params=params, headers=hdrs)
                except httpx.HTTPError as exc:
                    if attempt == self.max_retries:
                        raise SourceError(f"network error: {exc.__class__.__name__}") from exc
                    await asyncio.sleep(0.5 * (2 ** attempt))
                    continue
                if resp.status_code == 429 or resp.status_code >= 500:
                    if attempt == self.max_retries:
                        raise SourceError(f"HTTP {resp.status_code} after {attempt + 1} tries")
                    retry_after = resp.headers.get("Retry-After")
                    try:
                        delay = float(retry_after) if retry_after else 0.5 * (2 ** attempt)
                    except ValueError:
                        delay = 0.5 * (2 ** attempt)
                    # Never wait long: each source has a 10s total budget.
                    await asyncio.sleep(min(delay, 2.0))
                    continue
                if resp.status_code >= 400:
                    raise SourceError(f"HTTP {resp.status_code}")
                return resp.json()
        raise SourceError("unreachable")

    async def search(self, client: httpx.AsyncClient, query: str, lang: str) -> List[Paper]:
        raise NotImplementedError
