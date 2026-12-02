from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import db
from app.ai import gemini
from app.ai import service as ai
from app.schemas import (HealthResponse, SearchResponse, SummarizeRequest, SummarizeResponse, SynthesizeRequest,
                         SynthesizeResponse)
from app.search import service

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", db="ok" if await db.db_ok() else "down")


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=2, max_length=300, description="Research topic (FR/AR/EN)"),
    lang: Literal["fr", "ar", "en"] = "fr",
    session: Optional[AsyncSession] = Depends(db.get_session),
) -> SearchResponse:
    return await service.search(q.strip(), lang, session)


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(req: SummarizeRequest,
                    session: Optional[AsyncSession] = Depends(db.get_session)) -> SummarizeResponse:
    return await ai.summarize(req.paper_ids, req.lang, session)


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize(req: SynthesizeRequest,
                     session: Optional[AsyncSession] = Depends(db.get_session)) -> SynthesizeResponse:
    try:
        return await ai.synthesize(req.paper_ids, req.lang, req.query, session)
    except ai.NotEnoughSources:
        raise HTTPException(422, detail="not_enough_sources")
    except gemini.AIQuotaError:
        raise HTTPException(503, detail="quota")
    except gemini.AINotConfigured:
        raise HTTPException(503, detail="not_configured")
    except gemini.AIError:
        raise HTTPException(502, detail="ai_error")
