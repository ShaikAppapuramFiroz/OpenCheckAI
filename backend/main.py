"""
OpenCheckAI FastAPI application.

Exposes the authentication, document, corpus, analysis and reporting APIs.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from . import corpus as corpus_service
from .ai_detector import AIDetector
from .config import (
    ALLOWED_EXTENSIONS,
    CORS_ORIGINS,
    ENABLE_SEMANTIC,
    EMBEDDING_MODEL,
    LOGIN_LOCKOUT_SECONDS,
    LOGIN_MAX_ATTEMPTS,
    LOGIN_WINDOW_SECONDS,
    MAX_UPLOAD_SIZE,
    MIN_TEXT_LENGTH,
    REGISTER_MAX_ATTEMPTS,
    REPORTS_DIR,
    UPLOAD_DIR,
)
from .database import SessionLocal, get_db, init_db
from .document_processor import (
    DocumentProcessingError,
    DocumentProcessor,
    sanitize_filename,
)
from .highlight import build_highlights
from .models import Analysis, AnalysisMatch, Document, User
from .rate_limit import RateLimiter
from .report_generator import ReportGenerator
from .schemas import (
    AnalysisCompareRequest,
    AnalysisListOut,
    AnalysisOut,
    DashboardStats,
    DocumentListOut,
    DocumentOut,
    HealthResponse,
    MatchOut,
    ProfileUpdate,
    TextAnalysisRequest,
    TextDocumentCreate,
    TokenResponse,
    UploadResponse,
    UserCreate,
    UserLogin,
    UserOut,
)
from .security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from .similarity import ReferenceDocument, SimilarityEngine
from .similarity import normalize_text, split_passages, word_count

# --------------------------------------------------------------------------
# Logging
# --------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
)
logger = logging.getLogger("opencheckai.api")


# --------------------------------------------------------------------------
# Lifespan
# --------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        corpus_service.seed_global_corpus(db)
    logger.info("OpenCheckAI backend ready")
    yield


app = FastAPI(
    title="OpenCheckAI API",
    version="2.0.0",
    description=(
        "Research paper similarity and plagiarism detection API. Similarity is "
        "computed against a user-managed reference corpus and is not proof of "
        "plagiarism."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------
# Shared singletons (loaded lazily so the process starts fast)
# --------------------------------------------------------------------------
processor = DocumentProcessor()
report_generator = ReportGenerator()

login_limiter = RateLimiter(
    max_attempts=LOGIN_MAX_ATTEMPTS,
    window_seconds=LOGIN_WINDOW_SECONDS,
    lockout_seconds=LOGIN_LOCKOUT_SECONDS,
)
register_limiter = RateLimiter(
    max_attempts=REGISTER_MAX_ATTEMPTS,
    window_seconds=LOGIN_WINDOW_SECONDS,
    lockout_seconds=LOGIN_LOCKOUT_SECONDS,
)

_engine: Optional[SimilarityEngine] = None
_engine_lock = threading.Lock()
_ai_detector: Optional[AIDetector] = None
_ai_detector_lock = threading.Lock()


def get_engine() -> SimilarityEngine:
    global _engine
    if _engine is None:
        with _engine_lock:
            if _engine is None:
                _engine = SimilarityEngine(
                    embedding_model=EMBEDDING_MODEL, enable_semantic=ENABLE_SEMANTIC
                )
    return _engine


def get_ai_detector() -> AIDetector:
    global _ai_detector
    if _ai_detector is None:
        with _ai_detector_lock:
            if _ai_detector is None:
                _ai_detector = AIDetector()
    return _ai_detector


# --------------------------------------------------------------------------
# Exception handling
# --------------------------------------------------------------------------
@app.exception_handler(DocumentProcessingError)
async def _document_error_handler(_request: Request, exc: DocumentProcessingError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# --------------------------------------------------------------------------
# Health & meta
# --------------------------------------------------------------------------
@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        ai_detector=get_ai_detector().is_ready(),
        plagiarism_detector=True,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/api/meta")
def meta() -> dict:
    """Public metadata describing the engine configuration."""
    return {
        "name": "OpenCheckAI",
        "version": "2.0.0",
        "max_upload_bytes": MAX_UPLOAD_SIZE,
        "allowed_extensions": ALLOWED_EXTENSIONS,
        "embedding_model": EMBEDDING_MODEL if ENABLE_SEMANTIC else None,
        "semantic_enabled": ENABLE_SEMANTIC,
    }


# ==========================================================================
# AUTH
# ==========================================================================
def _client_ip(request: Request) -> str:
    """Best-effort client IP, honouring a single proxy hop."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _auth_limiter_key(request: Request, email: str) -> str:
    return f"{_client_ip(request)}|{email.lower()}"


@app.post(
    "/api/auth/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    email = payload.email.lower().strip()

    ip_key = f"register|{_client_ip(request)}"
    if register_limiter.is_blocked(ip_key):
        retry = register_limiter.retry_after(ip_key)
        raise HTTPException(
            status_code=429,
            detail=(
                "Too many accounts were created from this address. "
                f"Try again in {retry} seconds."
            ),
            headers={"Retry-After": str(retry)},
        )

    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing is not None:
        register_limiter.register_failure(ip_key)
        raise HTTPException(
            status_code=409, detail="An account with this email already exists."
        )

    try:
        hashed = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        institution=(payload.institution or "").strip() or None,
        hashed_password=hashed,
        token_version=1,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("Registered user %s", email)
    register_limiter.reset(ip_key)

    token, expires_in = create_access_token(user.id, user.email, user.token_version)
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserOut.model_validate(user)
    )


@app.post("/api/auth/login", response_model=TokenResponse)
def login(
    payload: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    email = payload.email.lower().strip()
    key = _auth_limiter_key(request, email)

    if login_limiter.is_blocked(key):
        retry = login_limiter.retry_after(key)
        raise HTTPException(
            status_code=429,
            detail=(
                "Too many failed sign-in attempts. "
                f"Try again in {retry} seconds."
            ),
            headers={"Retry-After": str(retry)},
        )

    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    # Always perform a hash comparison so timing does not reveal whether the
    # account exists.
    stored_hash = user.hashed_password if user else "$2b$12$" + "." * 53
    valid = verify_password(payload.password, stored_hash)

    if user is None or not valid:
        login_limiter.register_failure(key)
        raise HTTPException(status_code=401, detail="Incorrect email or password.")
    if not user.is_active:
        login_limiter.register_failure(key)
        raise HTTPException(status_code=403, detail="This account has been deactivated.")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    login_limiter.reset(key)

    token, expires_in = create_access_token(user.id, user.email, user.token_version)
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserOut.model_validate(user)
    )


@app.get("/api/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@app.put("/api/auth/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserOut:
    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.institution is not None:
        user.institution = payload.institution.strip() or None
    if payload.password:
        # Changing the password invalidates every token issued so far.
        if not verify_password(payload.current_password or "", user.hashed_password):
            raise HTTPException(
                status_code=403,
                detail="Your current password is not correct.",
            )
        try:
            user.hashed_password = hash_password(payload.password)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        user.token_version = (user.token_version or 1) + 1
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


# ==========================================================================
# DOCUMENTS
# ==========================================================================
def _store_upload(upload: UploadFile, owner_id: int, doc_type: str) -> Document:
    """Validate, persist and index an uploaded file."""
    original_name = upload.filename or "document"
    extension = Path(original_name).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type '{extension or 'unknown'}'. "
                f"Allowed types: {', '.join(ALLOWED_EXTENSIONS)}."
            ),
        )

    safe_name = sanitize_filename(original_name)
    owner_dir = UPLOAD_DIR / str(owner_id)
    owner_dir.mkdir(parents=True, exist_ok=True)
    stored_path = owner_dir / f"{uuid.uuid4().hex}_{safe_name}"

    size = 0
    try:
        with open(stored_path, "wb") as handle:
            while True:
                chunk = upload.file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_UPLOAD_SIZE:
                    handle.close()
                    stored_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "File exceeds the maximum size of "
                            f"{MAX_UPLOAD_SIZE // (1024 * 1024)} MB."
                        ),
                    )
                handle.write(chunk)
    finally:
        upload.file.close()

    if size == 0:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        text, words, chars, paragraphs = processor.process(str(stored_path))
    except DocumentProcessingError:
        stored_path.unlink(missing_ok=True)
        raise
    except Exception:
        stored_path.unlink(missing_ok=True)
        logger.exception("Unexpected failure processing %s", original_name)
        raise HTTPException(
            status_code=400, detail="The uploaded file could not be processed."
        )

    return Document(
        owner_id=owner_id,
        filename=safe_name,
        stored_path=str(stored_path),
        doc_type=doc_type,
        file_type=extension.lstrip("."),
        size_bytes=size,
        word_count=words,
        char_count=chars,
        paragraph_count=paragraphs,
        extracted_text=text,
        status="ready",
    )


@app.post(
    "/api/documents/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(default="paper"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UploadResponse:
    if doc_type not in ("paper", "reference"):
        raise HTTPException(
            status_code=422, detail="doc_type must be 'paper' or 'reference'."
        )

    document = _store_upload(file, user.id, doc_type)
    db.add(document)
    db.commit()
    db.refresh(document)
    logger.info("User %s uploaded %s (%s)", user.id, document.filename, doc_type)

    message = (
        "Document uploaded and added to the reference corpus."
        if doc_type == "reference"
        else "Paper uploaded successfully."
    )
    return UploadResponse(
        document=DocumentOut.model_validate(document), message=message
    )


@app.post(
    "/api/documents/text",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_text_document(
    payload: TextDocumentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UploadResponse:
    """Store pasted text as a document so it can be analysed and reported on."""
    text = normalize_text(payload.text or "")
    if len(text) < MIN_TEXT_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=(
                f"The text is too short to analyse "
                f"({len(text)} characters, minimum {MIN_TEXT_LENGTH})."
            ),
        )

    title = (payload.title or "Pasted text").strip() or "Pasted text"
    safe_name = sanitize_filename(title)
    if not safe_name.lower().endswith(".txt"):
        safe_name = f"{safe_name}.txt"

    owner_dir = UPLOAD_DIR / str(user.id)
    owner_dir.mkdir(parents=True, exist_ok=True)
    stored_path = owner_dir / f"{uuid.uuid4().hex}_{safe_name}"
    stored_path.write_text(text, encoding="utf-8")

    document = Document(
        owner_id=user.id,
        filename=safe_name,
        stored_path=str(stored_path),
        doc_type=payload.doc_type,
        file_type="txt",
        size_bytes=len(text.encode("utf-8")),
        word_count=word_count(text),
        char_count=len(text),
        paragraph_count=len(split_passages(text)),
        extracted_text=text,
        status="ready",
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    message = (
        "Text added to the reference corpus."
        if payload.doc_type == "reference"
        else "Text stored as a document."
    )
    return UploadResponse(
        document=DocumentOut.model_validate(document), message=message
    )


@app.post(
    "/api/analysis/text",
    status_code=status.HTTP_201_CREATED,
)
def analyze_text(
    payload: TextAnalysisRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """Analyse pasted text directly - similarity against the corpus plus an
    AI-authorship estimate - without storing it as a document."""
    text = (payload.text or "").strip()
    if len(text) < MIN_TEXT_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=(
                f"The text is too short to analyse "
                f"({len(text)} characters, minimum {MIN_TEXT_LENGTH})."
            ),
        )

    started = time.perf_counter()
    references = corpus_service.get_reference_documents(db, user.id, scope="corpus")
    result = get_engine().compare(text, references)
    ai_result = get_ai_detector().analyze(text)
    highlights = build_highlights(
        text,
        ai_result.get("sentence_analysis", []),
        result.sentence_matches,
    )

    return {
        "word_count": word_count(text),
        "char_count": len(text),
        "processing_ms": int((time.perf_counter() - started) * 1000),
        "highlights": highlights,
        "similarity": {
            "overall_similarity": result.overall_similarity,
            "originality_score": result.originality_score,
            "max_similarity": result.max_similarity,
            "matched_passages": result.matched_passages,
            "matched_documents": result.matched_documents,
            "total_passages": result.total_passages,
            "high_count": result.high_count,
            "medium_count": result.medium_count,
            "low_count": result.low_count,
            "distribution": result.distribution,
            "source_breakdown": result.source_breakdown,
            "methodology": result.methodology,
            "matches": [
                {
                    "passage_index": m.passage_index,
                    "passage_text": m.passage_text,
                    "matched_text": m.matched_text,
                    "source_document_id": m.source_document_id,
                    "source_document_name": m.source_document_name,
                    "score": round(m.score, 4),
                    "tfidf_score": round(m.tfidf_score, 4),
                    "semantic_score": round(m.semantic_score, 4),
                    "jaccard_score": round(m.jaccard_score, 4),
                    "containment_score": round(m.containment_score, 4),
                    "level": m.level,
                }
                for m in result.matches
            ],
            "sentence_matches": result.sentence_matches,
        },
        "ai_detection": ai_result,
    }


@app.get("/api/documents", response_model=DocumentListOut)
def list_documents(
    doc_type: Optional[str] = Query(default=None, pattern="^(paper|reference)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DocumentListOut:
    stmt = select(Document).where(
        or_(Document.owner_id == user.id, Document.owner_id.is_(None))
    )
    if doc_type:
        stmt = stmt.where(Document.doc_type == doc_type)
    rows = db.execute(stmt.order_by(Document.created_at.desc())).scalars().all()
    return DocumentListOut(
        documents=[DocumentOut.model_validate(d) for d in rows],
        total=len(rows),
    )


@app.get("/api/documents/{document_id}", response_model=DocumentOut)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DocumentOut:
    document = db.get(Document, document_id)
    if document is None or (
        document.owner_id != user.id and document.owner_id is not None
    ):
        raise HTTPException(status_code=404, detail="Document not found.")
    return DocumentOut.model_validate(document)


@app.get("/api/documents/{document_id}/text")
def get_document_text(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    document = db.get(Document, document_id)
    if document is None or (
        document.owner_id != user.id and document.owner_id is not None
    ):
        raise HTTPException(status_code=404, detail="Document not found.")
    return {
        "id": document.id,
        "filename": document.filename,
        "text": document.extracted_text,
        "word_count": document.word_count,
    }


@app.delete("/api/documents/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    document = db.get(Document, document_id)
    if document is None or document.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found.")

    if document.stored_path:
        try:
            Path(document.stored_path).unlink(missing_ok=True)
        except OSError:
            logger.warning("Could not remove file %s", document.stored_path)

    db.delete(document)
    db.commit()
    return {"message": "Document deleted.", "id": document_id}


# ==========================================================================
# CORPUS
# ==========================================================================
@app.get("/api/corpus")
def list_corpus(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    references = corpus_service.get_reference_documents(db, user.id, scope="corpus")
    return {
        "total": len(references),
        "documents": [
            {"id": r.id, "name": r.name, "word_count": len(r.text.split())}
            for r in references
        ],
        "note": (
            "Similarity detection is limited to the documents in this corpus. "
            "OpenCheckAI does not search the internet or commercial plagiarism "
            "databases."
        ),
    }


# ==========================================================================
# ANALYSIS
# ==========================================================================
def _analysis_to_out(analysis: Analysis, include_matches: bool = True) -> AnalysisOut:
    matches: list[MatchOut] = []
    if include_matches:
        matches = [
            MatchOut(
                passage_index=m.passage_index,
                passage_text=m.passage_text,
                matched_text=m.matched_text,
                source_document_id=m.source_document_id,
                source_document_name=m.source_document_name,
                score=round(m.score, 4),
                tfidf_score=round(m.tfidf_score, 4),
                semantic_score=round(m.semantic_score, 4),
                jaccard_score=round(m.jaccard_score, 4),
                containment_score=round(m.containment_score, 4),
                level=m.level,
            )
            for m in analysis.matches
        ]

    comparison_name = None
    if analysis.comparison_document_id:
        comparison = analysis.comparison
        comparison_name = comparison.filename if comparison else None

    return AnalysisOut(
        id=analysis.id,
        public_id=analysis.public_id,
        status=analysis.status,
        error_message=analysis.error_message,
        document_id=analysis.document_id,
        document_name=analysis.document.filename if analysis.document else "",
        document_type=analysis.document.file_type if analysis.document else "",
        comparison_document_id=analysis.comparison_document_id,
        comparison_document_name=comparison_name,
        overall_similarity=analysis.overall_similarity,
        originality_score=analysis.originality_score,
        max_similarity=analysis.max_similarity,
        matched_passages=analysis.matched_passages,
        matched_documents=analysis.matched_documents,
        total_passages=analysis.total_passages,
        high_count=analysis.high_count,
        medium_count=analysis.medium_count,
        low_count=analysis.low_count,
        processing_ms=analysis.processing_ms,
        distribution=analysis.distribution or {},
        source_breakdown=analysis.source_breakdown or [],
        methodology=analysis.methodology or {},
        matches=matches,
        sentence_matches=analysis.sentence_matches or [],
        ai_detection=analysis.ai_detection or {},
        created_at=analysis.created_at,
        completed_at=analysis.completed_at,
    )


def _run_analysis(
    analysis_id: int,
    document_id: int,
    comparison_document_id: Optional[int],
    scope: str,
    owner_id: int,
) -> None:
    """Execute the analysis in a background thread."""
    db = SessionLocal()
    started = time.perf_counter()
    try:
        analysis = db.get(Analysis, analysis_id)
        if analysis is None:
            return
        analysis.status = "processing"
        db.commit()

        document = db.get(Document, document_id)
        if document is None or document.owner_id != owner_id:
            analysis.status = "failed"
            analysis.error_message = "The analysed document is no longer available."
            db.commit()
            return

        candidate_text = document.extracted_text or ""
        if len(candidate_text) < 100:
            analysis.status = "failed"
            analysis.error_message = "The document contains too little text to analyse."
            db.commit()
            return

        references = corpus_service.get_reference_documents(
            db, owner_id, scope=scope, exclude_document_id=document_id
        )

        # A direct comparison against a second document of the user's own.
        if comparison_document_id:
            other = db.get(Document, comparison_document_id)
            if other is not None and other.owner_id == owner_id:
                references = [
                    ReferenceDocument(
                        id=other.id, name=other.filename, text=other.extracted_text
                    )
                ] + references

        result = get_engine().compare(candidate_text, references)

        ai_result = get_ai_detector().analyze(candidate_text)

        analysis.overall_similarity = result.overall_similarity
        analysis.originality_score = result.originality_score
        analysis.max_similarity = result.max_similarity
        analysis.matched_passages = result.matched_passages
        analysis.matched_documents = result.matched_documents
        analysis.total_passages = result.total_passages
        analysis.high_count = result.high_count
        analysis.medium_count = result.medium_count
        analysis.low_count = result.low_count
        analysis.distribution = result.distribution
        analysis.source_breakdown = result.source_breakdown
        analysis.methodology = result.methodology
        analysis.sentence_matches = result.sentence_matches
        analysis.ai_detection = ai_result
        analysis.processing_ms = int((time.perf_counter() - started) * 1000)
        analysis.status = "completed"
        analysis.completed_at = datetime.now(timezone.utc)

        for match in result.matches:
            db.add(
                AnalysisMatch(
                    analysis_id=analysis.id,
                    passage_index=match.passage_index,
                    passage_text=match.passage_text,
                    source_document_id=match.source_document_id,
                    source_document_name=match.source_document_name,
                    matched_text=match.matched_text,
                    score=match.score,
                    tfidf_score=match.tfidf_score,
                    semantic_score=match.semantic_score,
                    jaccard_score=match.jaccard_score,
                    containment_score=match.containment_score,
                    level=match.level,
                )
            )
        db.commit()
        logger.info(
            "Analysis %s completed: %.2f%% similarity across %d passages",
            analysis.public_id,
            analysis.overall_similarity,
            analysis.total_passages,
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Analysis %s failed", analysis_id)
        db.rollback()
        analysis = db.get(Analysis, analysis_id)
        if analysis is not None:
            analysis.status = "failed"
            analysis.error_message = str(exc)[:500]
            analysis.processing_ms = int((time.perf_counter() - started) * 1000)
            db.commit()
    finally:
        db.close()


@app.post(
    "/api/analysis/compare",
    response_model=AnalysisOut,
    status_code=status.HTTP_201_CREATED,
)
def compare(
    payload: AnalysisCompareRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalysisOut:
    document = db.get(Document, payload.document_id)
    if document is None or document.owner_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found.")

    if payload.comparison_document_id is not None:
        other = db.get(Document, payload.comparison_document_id)
        if other is None or other.owner_id != user.id:
            raise HTTPException(
                status_code=404, detail="Comparison document not found."
            )
        if other.id == document.id:
            raise HTTPException(
                status_code=422, detail="Choose two different documents to compare."
            )

    public_id = f"ana_{uuid.uuid4().hex[:16]}"
    analysis = Analysis(
        public_id=public_id,
        owner_id=user.id,
        document_id=document.id,
        comparison_document_id=payload.comparison_document_id,
        status="queued",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    threading.Thread(
        target=_run_analysis,
        args=(
            analysis.id,
            document.id,
            payload.comparison_document_id,
            payload.scope,
            user.id,
        ),
        daemon=True,
    ).start()

    db.refresh(analysis)
    return _analysis_to_out(analysis, include_matches=False)


@app.get("/api/analysis/history", response_model=AnalysisListOut)
def analysis_history(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalysisListOut:
    rows = db.execute(
        select(Analysis)
        .where(Analysis.owner_id == user.id)
        .order_by(Analysis.created_at.desc())
        .limit(limit)
    ).scalars().all()
    return AnalysisListOut(
        analyses=[_analysis_to_out(a, include_matches=False) for a in rows],
        total=len(rows),
    )


@app.get("/api/analysis/{public_id}", response_model=AnalysisOut)
def get_analysis(
    public_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AnalysisOut:
    analysis = db.execute(
        select(Analysis).where(
            Analysis.public_id == public_id, Analysis.owner_id == user.id
        )
    ).scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return _analysis_to_out(analysis)


@app.delete("/api/analysis/{public_id}")
def delete_analysis(
    public_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    analysis = db.execute(
        select(Analysis).where(
            Analysis.public_id == public_id, Analysis.owner_id == user.id
        )
    ).scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    db.delete(analysis)
    db.commit()
    (REPORTS_DIR / f"{public_id}.pdf").unlink(missing_ok=True)
    return {"message": "Analysis deleted.", "id": public_id}


@app.get("/api/dashboard", response_model=DashboardStats)
def dashboard(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> DashboardStats:
    total_documents = db.execute(
        select(func.count(Document.id)).where(Document.owner_id == user.id)
    ).scalar_one()

    total_analyses = db.execute(
        select(func.count(Analysis.id)).where(Analysis.owner_id == user.id)
    ).scalar_one()

    avg = db.execute(
        select(func.avg(Analysis.overall_similarity)).where(Analysis.owner_id == user.id)
    ).scalar_one() or 0.0

    highest = db.execute(
        select(func.max(Analysis.overall_similarity)).where(Analysis.owner_id == user.id)
    ).scalar_one() or 0.0

    flagged = db.execute(
        select(func.count(Analysis.id)).where(
            Analysis.owner_id == user.id, Analysis.overall_similarity >= 25
        )
    ).scalar_one()

    recent = db.execute(
        select(Analysis)
        .where(Analysis.owner_id == user.id)
        .order_by(Analysis.created_at.desc())
        .limit(5)
    ).scalars().all()

    return DashboardStats(
        total_documents=total_documents,
        total_analyses=total_analyses,
        average_similarity=round(float(avg), 2),
        highest_similarity=round(float(highest), 2),
        flagged_analyses=flagged,
        corpus_size=corpus_service.corpus_size(db),
        recent_analyses=[_analysis_to_out(a, include_matches=False) for a in recent],
    )


# ==========================================================================
# REPORTS
# ==========================================================================
@app.get("/api/reports/{public_id}/download")
def download_report(
    public_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> FileResponse:
    analysis = db.execute(
        select(Analysis).where(
            Analysis.public_id == public_id, Analysis.owner_id == user.id
        )
    ).scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    if analysis.status != "completed":
        raise HTTPException(status_code=409, detail="The analysis is not finished yet.")

    matches = [
        {
            "passage_index": m.passage_index,
            "passage_text": m.passage_text,
            "matched_text": m.matched_text,
            "source_document_id": m.source_document_id,
            "source_document_name": m.source_document_name,
            "score": m.score,
            "tfidf_score": m.tfidf_score,
            "semantic_score": m.semantic_score,
            "jaccard_score": m.jaccard_score,
            "containment_score": m.containment_score,
            "level": m.level,
        }
        for m in analysis.matches
    ]

    payload = {
        "public_id": analysis.public_id,
        "document_name": analysis.document.filename if analysis.document else "",
        "document_word_count": analysis.document.word_count if analysis.document else 0,
        "created_at": analysis.created_at,
        "overall_similarity": analysis.overall_similarity,
        "originality_score": analysis.originality_score,
        "matched_passages": analysis.matched_passages,
        "matched_documents": analysis.matched_documents,
        "total_passages": analysis.total_passages,
        "high_count": analysis.high_count,
        "medium_count": analysis.medium_count,
        "low_count": analysis.low_count,
        "processing_ms": analysis.processing_ms,
        "distribution": analysis.distribution,
        "source_breakdown": analysis.source_breakdown,
        "methodology": analysis.methodology,
        "corpus_size": (analysis.methodology or {}).get("reference_documents", 0),
    }

    path = report_generator.generate_pdf(payload, matches)
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=f"OpenCheckAI-{analysis.public_id}.pdf",
    )


@app.get("/api/analysis/{public_id}/highlights")
def analysis_highlights(
    public_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """Return the annotated text of an analysis.

    Every segment of the document is returned with the flags that apply to it:
    the AI-authorship estimate for the sentence and the source of any
    near-verbatim overlap with the reference corpus.
    """
    analysis = db.execute(
        select(Analysis).where(
            Analysis.public_id == public_id, Analysis.owner_id == user.id
        )
    ).scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    document = db.get(Document, analysis.document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")

    text = document.extracted_text or ""
    ai_result = analysis.ai_detection or {}
    if not ai_result:
        ai_result = get_ai_detector().analyze(text)

    plagiarism_sentences = analysis.sentence_matches or []
    ai_sentences = ai_result.get("sentence_analysis", [])

    segments = build_highlights(text, ai_sentences, plagiarism_sentences)

    return {
        "public_id": analysis.public_id,
        "document_name": document.filename,
        "text": text,
        "segments": segments,
        "ai_sentence_count": sum(1 for s in ai_sentences if s.get("is_ai_likely")),
        "plagiarism_sentence_count": len(plagiarism_sentences),
        "ai_detection": ai_result,
        "legend": [
            {
                "key": "ai",
                "label": "Likely AI-generated",
                "description": (
                    "The classifier scored this sentence above the "
                    "AI-likely threshold."
                ),
            },
            {
                "key": "plagiarism",
                "label": "Copied from corpus",
                "description": (
                    "This sentence shares a near-verbatim run of words with a "
                    "document in the reference corpus."
                ),
            },
        ],
    }


@app.get("/api/analysis/{public_id}/ai-detection")
def ai_detection(
    public_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    """Run AI-authorship estimation over an analysed document."""
    analysis = db.execute(
        select(Analysis).where(
            Analysis.public_id == public_id, Analysis.owner_id == user.id
        )
    ).scalar_one_or_none()
    if analysis is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    document = db.get(Document, analysis.document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return get_ai_detector().analyze(document.extracted_text)


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=False)
