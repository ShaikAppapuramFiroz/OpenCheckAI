"""
Application configuration for OpenCheckAI.

All settings are read from environment variables so the same code runs
against SQLite (local/dev) or PostgreSQL / MySQL (production) without
code changes.  Defaults are chosen so that `uvicorn backend.main:app`
works out of the box.
"""

import os
import secrets
from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("OPENCHECKAI_DATA_DIR", BASE_DIR / "data"))
UPLOAD_DIR = Path(os.getenv("OPENCHECKAI_UPLOAD_DIR", DATA_DIR / "uploads"))
REPORTS_DIR = Path(os.getenv("OPENCHECKAI_REPORTS_DIR", DATA_DIR / "reports"))
CORPUS_DIR = Path(os.getenv("OPENCHECKAI_CORPUS_DIR", DATA_DIR / "corpus"))
MODELS_DIR = Path(os.getenv("OPENCHECKAI_MODELS_DIR", DATA_DIR / "models"))

for _d in (DATA_DIR, UPLOAD_DIR, REPORTS_DIR, CORPUS_DIR, MODELS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
# NOTE: the default is a local SQLite file.  To use PostgreSQL or MySQL set
# e.g.  DATABASE_URL=postgresql+psycopg://user:pass@host/db
# Nothing in the application depends on SQLite specific behaviour.
DEFAULT_DATABASE_URL = f"sqlite:///{(DATA_DIR / 'opencheckai.db').as_posix()}"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)


# --------------------------------------------------------------------------
# Security / auth
# --------------------------------------------------------------------------
JWT_SECRET = os.getenv("JWT_SECRET") or os.getenv("OPENCHECKAI_JWT_SECRET")
if not JWT_SECRET:
    # Persist a generated secret so sessions survive a restart in dev.
    _secret_file = DATA_DIR / ".jwt_secret"
    if _secret_file.exists():
        JWT_SECRET = _secret_file.read_text().strip()
    else:
        JWT_SECRET = secrets.token_urlsafe(48)
        _secret_file.write_text(JWT_SECRET)
    try:
        _secret_file.chmod(0o600)
    except OSError:
        pass

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))
PASSWORD_MIN_LENGTH = int(os.getenv("PASSWORD_MIN_LENGTH", "8"))

# Brute-force protection for the auth endpoints.  Counters are keyed by client
# IP and by account; both must stay under the limit.
LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "8"))
LOGIN_WINDOW_SECONDS = int(os.getenv("LOGIN_WINDOW_SECONDS", "900"))
LOGIN_LOCKOUT_SECONDS = int(os.getenv("LOGIN_LOCKOUT_SECONDS", "900"))
REGISTER_MAX_ATTEMPTS = int(os.getenv("REGISTER_MAX_ATTEMPTS", "5"))


# --------------------------------------------------------------------------
# Uploads
# --------------------------------------------------------------------------
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", str(15 * 1024 * 1024)))  # 15 MB
ALLOWED_EXTENSIONS = [".pdf", ".docx", ".txt"]

# Magic bytes we expect for each type - used to reject spoofed files.
FILE_SIGNATURES = {
    ".pdf": [b"%PDF-"],
    ".docx": [b"PK\x03\x04"],
    ".txt": [],
}

MIN_TEXT_LENGTH = int(os.getenv("MIN_TEXT_LENGTH", "100"))
MIN_SENTENCE_LENGTH = int(os.getenv("MIN_SENTENCE_LENGTH", "5"))


# --------------------------------------------------------------------------
# CORS
# --------------------------------------------------------------------------
# The sandbox preview is served from a cross-origin iframe, so the API has to
# accept the preview hostnames.  `*` is safe here because authentication is
# carried by an explicit Bearer token (never by cookies), so there is no
# CSRF surface.
_cors_raw = os.getenv("CORS_ORIGINS", "*")
if _cors_raw.strip() == "*":
    CORS_ORIGINS = ["*"]
else:
    CORS_ORIGINS = [o.strip() for o in _cors_raw.split(",") if o.strip()]


# --------------------------------------------------------------------------
# AI / similarity engine
# --------------------------------------------------------------------------
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
ENABLE_SEMANTIC = os.getenv("ENABLE_SEMANTIC", "1") not in ("0", "false", "False")
AI_DETECTION_MODEL = os.getenv("AI_DETECTION_MODEL", "openai-community/roberta-base-openai-detector")

# Weights of the explainable combined score.
WEIGHT_TFIDF = float(os.getenv("WEIGHT_TFIDF", "0.45"))
WEIGHT_SEMANTIC = float(os.getenv("WEIGHT_SEMANTIC", "0.35"))
WEIGHT_JACCARD = float(os.getenv("WEIGHT_JACCARD", "0.20"))

# Similarity thresholds used to categorise a passage match.
HIGH_SIMILARITY_THRESHOLD = float(os.getenv("HIGH_SIMILARITY_THRESHOLD", "0.80"))
MEDIUM_SIMILARITY_THRESHOLD = float(os.getenv("MEDIUM_SIMILARITY_THRESHOLD", "0.65"))
LOW_SIMILARITY_THRESHOLD = float(os.getenv("LOW_SIMILARITY_THRESHOLD", "0.45"))

# A passage below this is not reported as a match at all.
MATCH_THRESHOLD = float(os.getenv("MATCH_THRESHOLD", "0.45"))

# Evidence gate: a passage is only reported as a match when it carries
# *lexical* evidence as well as a strong combined score.  Without this a
# topically-similar but differently-worded passage would be flagged.
MIN_TFIDF_FOR_MATCH = float(os.getenv("MIN_TFIDF_FOR_MATCH", "0.25"))
MIN_JACCARD_FOR_MATCH = float(os.getenv("MIN_JACCARD_FOR_MATCH", "0.10"))

# Minimum number of shared 3-word shingles for a sentence to be considered
# copied rather than merely similar.
MIN_SHARED_SHINGLES = int(os.getenv("MIN_SHARED_SHINGLES", "4"))

# Minimum share of a sentence's own 3-word shingles that must also appear in
# the source.  A fixed count is not enough: four shared shingles in a long
# sentence can be a common phrase, whereas half of the sentence's shingles
# means the sentence really was copied.
MIN_SHARED_SHINGLE_COVERAGE = float(os.getenv("MIN_SHARED_SHINGLE_COVERAGE", "0.5"))

# Minimum share of a candidate passage's 3-word shingles that must appear in
# the matched source passage.  This is the containment test: it separates
# "these two passages talk about the same thing" from "this passage copies
# from that one".
MIN_PASSAGE_CONTAINMENT = float(os.getenv("MIN_PASSAGE_CONTAINMENT", "0.15"))

# Minimum number of words a sentence must have to be checked for copying.
MIN_SENTENCE_WORDS = int(os.getenv("MIN_SENTENCE_WORDS", "8"))

# Number of consecutive sentences that form one context window for the AI
# classifier.  The classifier was trained on whole passages, so scoring
# isolated sentences is unreliable.
AI_WINDOW_SENTENCES = int(os.getenv("AI_WINDOW_SENTENCES", "3"))

# Minimum number of words a candidate passage must have before it is scored.
MIN_PASSAGE_WORDS = int(os.getenv("MIN_PASSAGE_WORDS", "25"))

# AI detection thresholds.
AI_SENTENCE_THRESHOLD = float(os.getenv("AI_SENTENCE_THRESHOLD", "0.85"))
AI_OVERALL_MIXED_THRESHOLD = float(os.getenv("AI_OVERALL_MIXED_THRESHOLD", "0.45"))
AI_OVERALL_HIGH_THRESHOLD = float(os.getenv("AI_OVERALL_HIGH_THRESHOLD", "0.75"))
AI_MIN_DOCUMENT_CHARS = int(os.getenv("AI_MIN_DOCUMENT_CHARS", "300"))

# Short fragments (headings, labels, single words) carry no reliable signal for
# a sequence classifier - they are reported but never flagged as AI and they
# do not contribute to the document-level probability.
AI_MIN_SENTENCE_WORDS = int(os.getenv("AI_MIN_SENTENCE_WORDS", "8"))

# Causal language model used for a genuine perplexity estimate.  It is loaded
# lazily and only when the metric is actually requested.
AI_PERPLEXITY_MODEL = os.getenv("AI_PERPLEXITY_MODEL", "distilgpt2")
AI_PERPLEXITY_ENABLED = os.getenv("AI_PERPLEXITY_ENABLED", "1") not in ("0", "false", "False")
AI_PERPLEXITY_MAX_TOKENS = int(os.getenv("AI_PERPLEXITY_MAX_TOKENS", "512"))
AI_PERPLEXITY_SENTENCE_MAX_TOKENS = int(os.getenv("AI_PERPLEXITY_SENTENCE_MAX_TOKENS", "96"))
