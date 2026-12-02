"""Minimal async client for the Gemini REST API (JSON output mode).
The API key is sent in a header, never in the URL, and never leaves the backend."""
import asyncio
import json
from typing import Any, Dict

import httpx

from app.config import settings

API = "https://generativelanguage.googleapis.com/v1beta/models"


class AIError(Exception):
    """Generic failure of the AI provider."""


class AIQuotaError(AIError):
    """Free-tier quota or rate limit reached (HTTP 429)."""


class AINotConfigured(AIError):
    """GEMINI_API_KEY is missing."""


async def generate_json(prompt: str, schema: Dict[str, Any], *, temperature: float = 0.2,
                        timeout_s: float = 45.0) -> Dict[str, Any]:
    if not settings.gemini_api_key:
        raise AINotConfigured("GEMINI_API_KEY is not set")
    body = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": temperature,
            "responseMimeType": "application/json",
            "responseSchema": schema,
        },
    }
    url = f"{API}/{settings.gemini_model}:generateContent"
    headers = {"x-goog-api-key": settings.gemini_api_key}
    async with httpx.AsyncClient(timeout=timeout_s) as client:
        for attempt in range(2):
            try:
                resp = await client.post(url, json=body, headers=headers)
            except httpx.HTTPError as exc:
                if attempt == 1:
                    raise AIError(f"network error: {exc.__class__.__name__}") from exc
                await asyncio.sleep(1.0)
                continue
            if resp.status_code == 429:
                raise AIQuotaError("Gemini quota or rate limit reached")
            if resp.status_code >= 500 and attempt == 0:
                await asyncio.sleep(1.0)
                continue
            if resp.status_code >= 400:
                raise AIError(f"Gemini HTTP {resp.status_code}")
            break
    data = resp.json()
    try:
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        return json.loads(text)
    except (KeyError, IndexError, json.JSONDecodeError) as exc:
        reason = (data.get("candidates") or [{}])[0].get("finishReason", "unknown")
        raise AIError(f"unusable Gemini response (finishReason={reason})") from exc
