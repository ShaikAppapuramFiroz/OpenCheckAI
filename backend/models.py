"""
ORM models for OpenCheckAI.

Tables
------
users            - registered accounts (bcrypt password hashes)
documents        - files uploaded by a user (papers AND reference documents)
analyses         - similarity analysis runs
analysis_matches - individual matched passages produced by an analysis
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    institution: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    # Bumped whenever the credentials change so previously issued tokens stop
    # working (for example after a password reset).
    token_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    documents: Mapped[List["Document"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", passive_deletes=True
    )
    analyses: Mapped[List["Analysis"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan", passive_deletes=True
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User id={self.id} email={self.email!r}>"


class Document(Base):
    """An uploaded file.

    ``doc_type`` is either ``paper`` (the document being analysed) or
    ``reference`` (added to the corpus so other uploads can be compared
    against it).
    """

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # NULL owner => a globally seeded reference document shared by all users.
    owner_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    doc_type: Mapped[str] = mapped_column(String(32), default="paper", nullable=False)
    file_type: Mapped[str] = mapped_column(String(16), nullable=False)  # pdf | docx | txt
    size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    word_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    char_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    paragraph_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="ready", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    owner: Mapped["User"] = relationship(back_populates="documents")
    analyses: Mapped[List["Analysis"]] = relationship(
        back_populates="document",
        foreign_keys="Analysis.document_id",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    __table_args__ = (Index("ix_documents_owner_type", "owner_id", "doc_type"),)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Document id={self.id} name={self.filename!r} type={self.doc_type}>"


class Analysis(Base):
    """One similarity analysis run against the reference corpus."""

    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    public_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # A second document when the user compares two of their own uploads.
    comparison_document_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )

    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    overall_similarity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    originality_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    max_similarity: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    matched_passages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    matched_documents: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_passages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    high_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    medium_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    low_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    processing_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Distribution + per-source breakdown + methodology, kept as JSON so the
    # schema does not need to change when the engine evolves.
    distribution: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    source_breakdown: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    methodology: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    # Sentence-level evidence used to highlight the document text.
    sentence_matches: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    ai_detection: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    owner: Mapped["User"] = relationship(back_populates="analyses")
    document: Mapped["Document"] = relationship(
        back_populates="analyses", foreign_keys=[document_id]
    )
    comparison: Mapped[Optional["Document"]] = relationship(
        foreign_keys=[comparison_document_id]
    )
    matches: Mapped[List["AnalysisMatch"]] = relationship(
        back_populates="analysis",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<Analysis id={self.id} public_id={self.public_id!r} "
            f"sim={self.overall_similarity:.2f}>"
        )


class AnalysisMatch(Base):
    """A single passage that matched a reference source."""

    __tablename__ = "analysis_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    analysis_id: Mapped[int] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), index=True, nullable=False
    )
    passage_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    passage_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_document_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    source_document_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    matched_text: Mapped[str] = mapped_column(Text, default="", nullable=False)

    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    tfidf_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    semantic_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    jaccard_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    containment_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    level: Mapped[str] = mapped_column(String(16), default="low", nullable=False)

    analysis: Mapped["Analysis"] = relationship(back_populates="matches")

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<AnalysisMatch analysis={self.analysis_id} "
            f"score={self.score:.3f} level={self.level}>"
        )
