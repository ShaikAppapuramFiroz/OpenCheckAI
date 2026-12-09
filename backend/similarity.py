"""
OpenCheckAI similarity engine.

This module implements the real comparison pipeline.  Nothing here is
randomised or hard-coded: every number returned is derived from the
documents being compared.

Pipeline
--------
1.  Pre-process: normalise unicode, de-hyphenate line breaks, collapse
    whitespace, strip control characters.
2.  Segment the candidate document into *passages* (paragraphs, with a
    sentence-level fallback for documents without paragraph breaks).
3.  Segment every reference document into passages as well.
4.  Score every (candidate passage, reference passage) pair with three
    independent, complementary similarity measures:
      * TF-IDF cosine similarity  (lexical / term-overlap evidence)
      * Semantic cosine similarity over Sentence-Transformers embeddings
        (meaning-level evidence)
      * Jaccard similarity over word 3-shingles (verbatim-overlap evidence)
5.  Combine the three into one explainable score using configurable weights.
6.  Aggregate the per-passage scores into an overall similarity figure.
7.  Bucket every match into high / medium / low similarity.

Explainability
--------------
Every match stores the three component scores alongside the combined score,
plus the exact text of the source passage that produced the match.  The
methodology dictionary returned alongside the results documents exactly how
the score was computed so a reader can verify it.

Important limitation
--------------------
Similarity is *not* proof of plagiarism.  A high score means "this text is
similar to a document in the reference corpus", nothing more.
"""

from __future__ import annotations

import logging
import math
import re
import threading
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import (
    HIGH_SIMILARITY_THRESHOLD,
    LOW_SIMILARITY_THRESHOLD,
    MATCH_THRESHOLD,
    MEDIUM_SIMILARITY_THRESHOLD,
    WEIGHT_JACCARD,
    WEIGHT_SEMANTIC,
    WEIGHT_TFIDF,
)

logger = logging.getLogger("opencheckai.engine")


# --------------------------------------------------------------------------
# Text pre-processing
# --------------------------------------------------------------------------
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_WS_RE = re.compile(r"[ \t\r\f\v]+")
_MULTI_NL_RE = re.compile(r"\n{2,}")
# "exam-\nple" -> "example"
_HYPHEN_BREAK_RE = re.compile(r"(\w)-\n(\w)")
# soft hyphen (U+00AD) and zero width chars
_INVISIBLE_RE = re.compile(r"[­-‍⁠﻿]")


def normalize_text(text: str) -> str:
    """Normalise raw extracted text into a clean comparable form."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE_RE.sub("", text)
    text = _CONTROL_RE.sub(" ", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _HYPHEN_BREAK_RE.sub(r"\1\2", text)
    text = _WS_RE.sub(" ", text)
    text = _MULTI_NL_RE.sub("\n\n", text)
    return text.strip()


# Sentence splitting with protection for common abbreviations.
_ABBREVIATIONS = {
    "e.g.", "i.e.", "et al.", "fig.", "eq.", "ref.", "no.", "vs.", "cf.",
    "dr.", "prof.", "mr.", "ms.", "st.", "approx.", "etc.", "al.",
}

_SENT_BOUNDARY_RE = re.compile(r"(?<=[.!?])[\"')\]]*\s+")


def split_sentences(text: str) -> List[str]:
    """Split text into sentences, keeping abbreviation boundaries intact."""
    if not text:
        return []
    pieces = _SENT_BOUNDARY_RE.split(text)
    sentences: List[str] = []
    buffer = ""
    for piece in pieces:
        candidate = (buffer + " " + piece).strip() if buffer else piece.strip()
        # Merge back if the previous piece ended with a known abbreviation.
        tail = candidate.split()[-1].lower() if candidate.split() else ""
        if tail in _ABBREVIATIONS or (len(tail) <= 2 and tail.endswith(".")):
            buffer = candidate
            continue
        if candidate:
            sentences.append(candidate)
        buffer = ""
    if buffer:
        sentences.append(buffer)
    return [s for s in sentences if s]


def split_passages(text: str, min_chars: int = 120) -> List[str]:
    """Split text into analysis passages.

    Paragraphs are preferred because they preserve the author's own
    structure.  Documents that use no blank lines (or whose paragraphs are
    tiny) fall back to sentence grouping so that no content is dropped.
    """
    text = (text or "").strip()
    if not text:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    paragraphs = [p for p in paragraphs if len(p) >= min_chars]

    if len(paragraphs) >= 2:
        return paragraphs

    # Fallback: group consecutive sentences into ~1200 character chunks.
    sentences = split_sentences(text.replace("\n", " "))
    chunks: List[str] = []
    current: List[str] = []
    length = 0
    for sentence in sentences:
        current.append(sentence)
        length += len(sentence) + 1
        if length >= 1200:
            chunks.append(" ".join(current))
            current = []
            length = 0
    if current:
        chunks.append(" ".join(current))
    return chunks or [text]


def word_count(text: str) -> int:
    return len(re.findall(r"\b[\w'-]+\b", text or ""))


# --------------------------------------------------------------------------
# Similarity primitives
# --------------------------------------------------------------------------
def _shingles(text: str, n: int = 3) -> set:
    """Word n-grams of a text (character-exact, lowercased)."""
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    if len(words) < n:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + n]) for i in range(len(words) - n + 1)}


def jaccard_similarity(a: str, b: str, n: int = 3) -> float:
    """Jaccard overlap of word n-gram shingles."""
    sa, sb = _shingles(a, n), _shingles(b, n)
    if not sa or not sb:
        return 0.0
    inter = len(sa & sb)
    if inter == 0:
        return 0.0
    return inter / len(sa | sb)


# --------------------------------------------------------------------------
# Data classes
# --------------------------------------------------------------------------
@dataclass
class ReferenceDocument:
    """A document that candidate papers are compared against."""

    id: Optional[int]
    name: str
    text: str


@dataclass
class PassageMatch:
    """One candidate passage matched against one reference passage."""

    passage_index: int
    passage_text: str
    matched_text: str
    source_document_id: Optional[int]
    source_document_name: str
    score: float
    tfidf_score: float
    semantic_score: float
    jaccard_score: float
    level: str = "low"
    matched_sentences: List[str] = field(default_factory=list)


@dataclass
class EngineResult:
    """Full result of one analysis run."""

    overall_similarity: float
    originality_score: float
    max_similarity: float
    matched_passages: int
    matched_documents: int
    total_passages: int
    high_count: int
    medium_count: int
    low_count: int
    distribution: Dict[str, float]
    source_breakdown: List[Dict]
    matches: List[PassageMatch]
    methodology: Dict


def classify(score: float) -> str:
    """Bucket a similarity score into high / medium / low."""
    if score >= HIGH_SIMILARITY_THRESHOLD:
        return "high"
    if score >= MEDIUM_SIMILARITY_THRESHOLD:
        return "medium"
    return "low"


# --------------------------------------------------------------------------
# Embedding helper (lazy, thread-safe singleton)
# --------------------------------------------------------------------------
class _Embedder:
    """Lazily loads the Sentence-Transformers model and caches embeddings."""

    def __init__(self, model_name: str):
        self.model_name = model_name
        self._model = None
        self._cache: Dict[str, np.ndarray] = {}
        self._lock = threading.Lock()

    def _load(self):
        if self._model is not None:
            return self._model
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading embedding model %s", self.model_name)
                self._model = SentenceTransformer(self.model_name)
        return self._model

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """Embed texts, using an in-process cache keyed by the text itself."""
        if not texts:
            return np.zeros((0, 384), dtype=np.float32)

        missing = [t for t in dict.fromkeys(texts) if t not in self._cache]
        if missing:
            model = self._load()
            vectors = model.encode(
                missing,
                batch_size=32,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            for text, vector in zip(missing, vectors):
                self._cache[text] = vector

        return np.vstack([self._cache[t] for t in texts])


_embedder: Optional[_Embedder] = None
_embedder_lock = threading.Lock()


def get_embedder(model_name: str) -> _Embedder:
    global _embedder
    if _embedder is None:
        with _embedder_lock:
            if _embedder is None:
                _embedder = _Embedder(model_name)
    return _embedder


# --------------------------------------------------------------------------
# The engine
# --------------------------------------------------------------------------
class SimilarityEngine:
    """Compares a candidate document against a set of reference documents."""

    def __init__(self, embedding_model: str, enable_semantic: bool = True):
        self.embedding_model = embedding_model
        self.enable_semantic = enable_semantic
        self._embedder = get_embedder(embedding_model) if enable_semantic else None

    # -- helpers ----------------------------------------------------------
    def _embed(self, texts: Sequence[str]) -> Optional[np.ndarray]:
        if not self.enable_semantic or self._embedder is None:
            return None
        try:
            return self._embedder.encode(texts)
        except Exception:
            logger.exception("Embedding failed - falling back to lexical scoring only")
            self.enable_semantic = False
            self._embedder = None
            return None

    @staticmethod
    def _ref_passages(documents: Iterable[ReferenceDocument]) -> Tuple[List[str], List[Tuple[Optional[int], str]]]:
        """Flatten reference documents into a passage list."""
        passages: List[str] = []
        owners: List[Tuple[Optional[int], str]] = []
        for doc in documents:
            for passage in split_passages(doc.text):
                passages.append(passage)
                owners.append((doc.id, doc.name))
        return passages, owners

    # -- public API -------------------------------------------------------
    def compare(
        self,
        candidate_text: str,
        reference_documents: Sequence[ReferenceDocument],
        include_sentence_details: bool = True,
    ) -> EngineResult:
        """Compare ``candidate_text`` against every reference document."""
        candidate_text = normalize_text(candidate_text)
        candidate_passages = split_passages(candidate_text)
        total_passages = len(candidate_passages)

        methodology = self._methodology(reference_documents, total_passages)

        if not candidate_passages or not reference_documents:
            return EngineResult(
                overall_similarity=0.0,
                originality_score=100.0,
                max_similarity=0.0,
                matched_passages=0,
                matched_documents=0,
                total_passages=total_passages,
                high_count=0,
                medium_count=0,
                low_count=0,
                distribution={"high": 0.0, "medium": 0.0, "low": 0.0, "unmatched": 100.0},
                source_breakdown=[],
                matches=[],
                methodology=methodology,
            )

        ref_passages, ref_owners = self._ref_passages(reference_documents)

        if not ref_passages:
            methodology["note"] = (
                "The reference corpus is empty, so no comparison could be performed."
            )
            return EngineResult(
                overall_similarity=0.0,
                originality_score=100.0,
                max_similarity=0.0,
                matched_passages=0,
                matched_documents=0,
                total_passages=total_passages,
                high_count=0,
                medium_count=0,
                low_count=0,
                distribution={"high": 0.0, "medium": 0.0, "low": 0.0, "unmatched": 100.0},
                source_breakdown=[],
                matches=[],
                methodology=methodology,
            )

        # ------------------------------------------------------------------
        # 1. TF-IDF cosine similarity
        # ------------------------------------------------------------------
        vectorizer = TfidfVectorizer(
            max_features=50000,
            ngram_range=(1, 2),
            sublinear_tf=True,
            stop_words="english",
            min_df=1,
        )
        all_texts = list(candidate_passages) + list(ref_passages)
        try:
            matrix = vectorizer.fit_transform(all_texts)
            cand_matrix = matrix[: len(candidate_passages)]
            ref_matrix = matrix[len(candidate_passages) :]
            tfidf_matrix = cosine_similarity(cand_matrix, ref_matrix)
        except ValueError:
            # Every document was empty after tokenisation.
            tfidf_matrix = np.zeros((len(candidate_passages), len(ref_passages)))

        # ------------------------------------------------------------------
        # 2. Semantic similarity (Sentence-Transformers)
        # ------------------------------------------------------------------
        semantic_matrix: Optional[np.ndarray] = None
        embeddings = self._embed(list(candidate_passages) + list(ref_passages))
        if embeddings is not None:
            cand_emb = embeddings[: len(candidate_passages)]
            ref_emb = embeddings[len(candidate_passages) :]
            semantic_matrix = cosine_similarity(cand_emb, ref_emb)

        # ------------------------------------------------------------------
        # 3. Jaccard over word 3-shingles
        # ------------------------------------------------------------------
        jaccard_matrix = np.zeros_like(tfidf_matrix)
        candidate_shingles = [_shingles(p) for p in candidate_passages]
        ref_shingles = [_shingles(p) for p in ref_passages]
        for i, cs in enumerate(candidate_shingles):
            if not cs:
                continue
            for j, rs in enumerate(ref_shingles):
                if not rs:
                    continue
                inter = len(cs & rs)
                if inter:
                    jaccard_matrix[i, j] = inter / len(cs | rs)

        # ------------------------------------------------------------------
        # 4. Combine into one explainable score
        # ------------------------------------------------------------------
        combined = (
            WEIGHT_TFIDF * tfidf_matrix
            + (WEIGHT_SEMANTIC * semantic_matrix if semantic_matrix is not None else 0.0)
            + WEIGHT_JACCARD * jaccard_matrix
        )
        if semantic_matrix is None:
            # Re-normalise the lexical weights so the score stays in 0..1.
            lexical_total = WEIGHT_TFIDF + WEIGHT_JACCARD
            combined = (
                (WEIGHT_TFIDF / lexical_total) * tfidf_matrix
                + (WEIGHT_JACCARD / lexical_total) * jaccard_matrix
            )
        combined = np.clip(combined, 0.0, 1.0)

        # ------------------------------------------------------------------
        # 5. Best reference passage per candidate passage
        # ------------------------------------------------------------------
        matches: List[PassageMatch] = []
        per_passage_scores: List[float] = []

        for i, passage in enumerate(candidate_passages):
            row = combined[i]
            best_idx = int(np.argmax(row))
            best_score = float(row[best_idx])
            per_passage_scores.append(best_score)

            if best_score < MATCH_THRESHOLD:
                continue

            source_id, source_name = ref_owners[best_idx]
            matched_text = ref_passages[best_idx]

            match = PassageMatch(
                passage_index=i,
                passage_text=passage,
                matched_text=matched_text,
                source_document_id=source_id,
                source_document_name=source_name,
                score=best_score,
                tfidf_score=float(tfidf_matrix[i, best_idx]),
                semantic_score=(
                    float(semantic_matrix[i, best_idx]) if semantic_matrix is not None else 0.0
                ),
                jaccard_score=float(jaccard_matrix[i, best_idx]),
                level=classify(best_score),
            )
            if include_sentence_details:
                match.matched_sentences = self._sentence_details(passage, matched_text)
            matches.append(match)

        # ------------------------------------------------------------------
        # 6. Aggregate
        # ------------------------------------------------------------------
        overall = self._overall_similarity(candidate_passages, per_passage_scores)
        originality = max(0.0, 100.0 - overall)
        max_similarity = max(per_passage_scores) if per_passage_scores else 0.0

        high = sum(1 for m in matches if m.level == "high")
        medium = sum(1 for m in matches if m.level == "medium")
        low = sum(1 for m in matches if m.level == "low")

        matched_ids = {m.source_document_id for m in matches}
        matched_documents = len(matched_ids)

        distribution = self._distribution(
            len(candidate_passages), high, medium, low
        )
        source_breakdown = self._source_breakdown(matches)
        methodology = self._methodology(reference_documents, total_passages)
        methodology["scoring_note"] = (
            "The overall similarity is the length-weighted share of the candidate "
            "document whose best-matching corpus passage scores at or above the "
            f"match threshold ({MATCH_THRESHOLD:.2f})."
        )

        return EngineResult(
            overall_similarity=round(overall, 2),
            originality_score=round(originality, 2),
            max_similarity=round(max_similarity, 4),
            matched_passages=len(matches),
            matched_documents=matched_documents,
            total_passages=total_passages,
            high_count=high,
            medium_count=medium,
            low_count=low,
            distribution=distribution,
            source_breakdown=source_breakdown,
            matches=sorted(matches, key=lambda m: m.score, reverse=True),
            methodology=methodology,
        )

    # -- aggregation helpers ---------------------------------------------
    @staticmethod
    def _overall_similarity(passages: Sequence[str], scores: Sequence[float]) -> float:
        """Length-weighted similarity: how much of the document is matched.

        A passage only contributes if its best score clears the match
        threshold; short passages weigh less so that a single short common
        sentence cannot dominate the score.
        """
        if not passages:
            return 0.0
        total_len = sum(len(p) for p in passages) or 1
        matched_weight = 0.0
        for passage, score in zip(passages, scores):
            if score >= MATCH_THRESHOLD:
                matched_weight += len(passage) * score
        return min(100.0, (matched_weight / total_len) * 100.0)

    @staticmethod
    def _distribution(total: int, high: int, medium: int, low: int) -> Dict[str, float]:
        if total <= 0:
            return {"high": 0.0, "medium": 0.0, "low": 0.0, "unmatched": 100.0}
        unmatched = max(0, total - (high + medium + low))
        pct = lambda n: round((n / total) * 100, 2)  # noqa: E731
        return {
            "high": pct(high),
            "medium": pct(medium),
            "low": pct(low),
            "unmatched": pct(unmatched),
        }

    @staticmethod
    def _source_breakdown(matches: Sequence[PassageMatch]) -> List[Dict]:
        """Aggregate matches per reference document."""
        by_source: Dict[Optional[int], Dict] = {}
        for m in matches:
            key = m.source_document_id if m.source_document_id is not None else m.source_document_name
            entry = by_source.setdefault(
                key,
                {
                    "source_document_id": m.source_document_id,
                    "source_document_name": m.source_document_name,
                    "matched_passages": 0,
                    "max_similarity": 0.0,
                    "avg_similarity": 0.0,
                    "_sum": 0.0,
                    "sample_text": "",
                },
            )
            entry["matched_passages"] += 1
            entry["_sum"] += m.score
            entry["max_similarity"] = max(entry["max_similarity"], m.score)
            if not entry["sample_text"]:
                entry["sample_text"] = m.matched_text[:400]

        breakdown = []
        for entry in by_source.values():
            count = entry["matched_passages"]
            entry["avg_similarity"] = round(entry["_sum"] / count, 4) if count else 0.0
            entry["max_similarity"] = round(entry["max_similarity"], 4)
            entry.pop("_sum", None)
            breakdown.append(entry)

        breakdown.sort(key=lambda e: e["max_similarity"], reverse=True)
        return breakdown

    @staticmethod
    def _sentence_details(passage: str, source: str) -> List[str]:
        """Find which sentences of the candidate passage also occur in the source."""
        source_shingles = _shingles(source)
        if not source_shingles:
            return []
        details = []
        for sentence in split_sentences(passage):
            shingles = _shingles(sentence)
            if not shingles:
                continue
            inter = len(shingles & source_shingles)
            if inter / len(shingles) >= 0.5:
                details.append(sentence)
        return details

    def _methodology(
        self, reference_documents: Sequence[ReferenceDocument], total_passages: int
    ) -> Dict:
        return {
            "pipeline": [
                "Text extraction (PDF via PyMuPDF, DOCX via python-docx, TXT directly)",
                "Unicode / whitespace normalisation and de-hyphenation",
                "Passage segmentation by paragraph, with sentence-window fallback",
                "TF-IDF (1-2 gram) cosine similarity over candidate and reference passages",
                (
                    "Sentence-Transformers cosine similarity ("
                    f"{self.embedding_model})"
                    if self.enable_semantic
                    else "Semantic similarity disabled"
                ),
                "Jaccard similarity over word 3-shingles",
                "Weighted combination of the three signals",
                "Thresholding, classification (high/medium/low) and aggregation",
            ],
            "weights": {
                "tfidf": WEIGHT_TFIDF,
                "semantic": WEIGHT_SEMANTIC if self.enable_semantic else 0.0,
                "jaccard": WEIGHT_JACCARD,
            },
            "thresholds": {
                "high": HIGH_SIMILARITY_THRESHOLD,
                "medium": MEDIUM_SIMILARITY_THRESHOLD,
                "low": LOW_SIMILARITY_THRESHOLD,
                "match": MATCH_THRESHOLD,
            },
            "embedding_model": self.embedding_model if self.enable_semantic else None,
            "reference_documents": len(reference_documents),
            "candidate_passages": total_passages,
            "limitations": (
                "Similarity is measured only against the documents in this "
                "reference corpus. It does not search the internet, commercial "
                "plagiarism databases, or unpublished sources. A high similarity "
                "score indicates overlapping text, which is evidence to review - "
                "not proof of plagiarism."
            ),
        }
