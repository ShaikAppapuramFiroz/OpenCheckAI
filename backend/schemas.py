"""
Pydantic schemas used for request validation and API responses.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --------------------------------------------------------------------------
# Health
# --------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    ai_detector: bool
    plagiarism_detector: bool
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# --------------------------------------------------------------------------
# Auth
# --------------------------------------------------------------------------
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    institution: Optional[str] = Field(default=None, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    institution: Optional[str] = None
    created_at: datetime
    last_login_at: Optional[datetime] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    institution: Optional[str] = Field(default=None, max_length=255)
    password: Optional[str] = Field(default=None, min_length=8, max_length=128)
    current_password: Optional[str] = Field(default=None, max_length=128)


# --------------------------------------------------------------------------
# Documents
# --------------------------------------------------------------------------
class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    doc_type: str
    file_type: str
    size_bytes: int
    word_count: int
    char_count: int
    paragraph_count: int
    status: str
    created_at: datetime


class DocumentListOut(BaseModel):
    documents: List[DocumentOut]
    total: int


class UploadResponse(BaseModel):
    document: DocumentOut
    message: str = "Upload successful"


class TextDocumentCreate(BaseModel):
    """Create a document from pasted text rather than an uploaded file."""

    text: str = Field(min_length=20, max_length=500_000)
    title: Optional[str] = Field(default=None, max_length=255)
    doc_type: str = Field(default="paper", pattern="^(paper|reference)$")


class TextAnalysisRequest(BaseModel):
    """Run AI-authorship estimation over raw text."""

    text: str = Field(min_length=20, max_length=500_000)


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------
class AnalysisCompareRequest(BaseModel):
    document_id: int
    # Optional second document: compare two of the user's own uploads.
    comparison_document_id: Optional[int] = None
    # Which documents to compare against.
    #   "corpus"      -> all reference documents (default)
    #   "documents"   -> only this user's uploaded papers
    #   "all"         -> everything the user can see
    scope: str = Field(default="corpus", pattern="^(corpus|documents|all)$")


class MatchOut(BaseModel):
    passage_index: int
    passage_text: str
    matched_text: str
    source_document_id: Optional[int] = None
    source_document_name: str
    score: float
    tfidf_score: float
    semantic_score: float
    jaccard_score: float
    containment_score: float = 0.0
    level: str


class AnalysisOut(BaseModel):
    id: int
    public_id: str
    status: str
    error_message: Optional[str] = None

    document_id: int
    document_name: str
    document_type: str
    comparison_document_id: Optional[int] = None
    comparison_document_name: Optional[str] = None

    overall_similarity: float
    originality_score: float
    max_similarity: float
    matched_passages: int
    matched_documents: int
    total_passages: int
    high_count: int
    medium_count: int
    low_count: int
    processing_ms: int

    distribution: Dict[str, Any] = Field(default_factory=dict)
    source_breakdown: List[Dict[str, Any]] = Field(default_factory=list)
    methodology: Dict[str, Any] = Field(default_factory=dict)

    matches: List[MatchOut] = Field(default_factory=list)
    sentence_matches: List[Dict[str, Any]] = Field(default_factory=list)
    ai_detection: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    completed_at: Optional[datetime] = None


class HighlightSegmentOut(BaseModel):
    start: int
    end: int
    text: str
    ai_probability: float = 0.0
    is_ai_likely: bool = False
    plagiarism: Optional[Dict[str, Any]] = None


class HighlightResponse(BaseModel):
    segments: List[HighlightSegmentOut] = Field(default_factory=list)
    ai_sentence_count: int = 0
    plagiarism_sentence_count: int = 0
    legend: List[Dict[str, str]] = Field(default_factory=list)


class AnalysisListOut(BaseModel):
    analyses: List[AnalysisOut]
    total: int


class DashboardStats(BaseModel):
    total_documents: int
    total_analyses: int
    average_similarity: float
    highest_similarity: float
    flagged_analyses: int
    corpus_size: int
    recent_analyses: List[AnalysisOut] = Field(default_factory=list)
