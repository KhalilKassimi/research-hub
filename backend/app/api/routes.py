from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app import db
from app.schemas import HealthResponse, SearchResponse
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
