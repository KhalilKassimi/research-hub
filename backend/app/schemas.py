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


Lang = Literal["fr", "ar", "en"]


class Reference(BaseModel):
    n: int
    paper_id: str
    title: str
    url: Optional[str] = None
    year: Optional[int] = None
    authors: List[str] = Field(default_factory=list)


class SummarizeRequest(BaseModel):
    paper_ids: List[str] = Field(..., min_length=1, max_length=10)
    lang: Lang = "fr"


class PaperSummary(BaseModel):
    paper_id: str
    summary: Optional[str]
    language: str
    # Extra (non-breaking) fields for the UI.
    status: Literal["ok", "no_abstract", "not_found", "failed"] = "ok"
    references: List[Reference] = Field(default_factory=list)
    cached: bool = False
    error: Optional[str] = None


class SummarizeResponse(BaseModel):
    summaries: List[PaperSummary]


class SynthesizeRequest(BaseModel):
    paper_ids: List[str] = Field(..., min_length=2, max_length=10)
    lang: Lang = "fr"
    query: Optional[str] = Field(default=None, max_length=300)


class SynthesizeResponse(BaseModel):
    synthesis: str
    citations: List[Reference]
    language: str
    # Papers left out because they have no abstract (or were not found).
    excluded: List[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    db: Literal["ok", "down"]
