from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

SourceStatus = Literal["ok", "failed"]


class Paper(BaseModel):
    id: str
    title: str
    authors: List[str] = Field(default_factory=list)
    year: Optional[int] = None
    source: str
    abstract: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    oa_pdf_url: Optional[str] = None
    language: Optional[str] = None
    # Extra (non-breaking) field: other sources that returned the same paper.
    also_in: List[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    query: str
    lang: str
    results: List[Paper]
    sources_status: Dict[str, SourceStatus]
    # Extra (non-breaking) fields for debugging and the UI.
    sources_errors: Dict[str, str] = Field(default_factory=dict)
    cached: bool = False


class HealthResponse(BaseModel):
    status: str
    db: Literal["ok", "down"]
