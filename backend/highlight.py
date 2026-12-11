"""
Highlight builder.

Turns the two detection results - the AI-authorship estimate and the
sentence-level plagiarism scan - into a single list of text segments the UI
can render with inline highlights.

Both detectors work on character offsets into the *original* document text,
so the segments always line up with what the reader sees.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence


def _merge_flags(
    flags: Sequence[Dict],
    start: int,
    end: int,
) -> List[Dict]:
    """Return the flags that overlap ``[start, end)``."""
    return [
        flag
        for flag in flags
        if flag["end"] > start and flag["start"] < end
    ]


def build_highlights(
    text: str,
    ai_sentences: Sequence[Dict],
    plagiarism_sentences: Sequence[Dict],
) -> List[Dict]:
    """Build the list of highlight segments for ``text``.

    Each segment is a contiguous slice of the document with the flags that
    apply to it: ``ai`` (with the model probability) and ``plagiarism`` (with
    the score, level and the source document it was found in).
    """
    if not text:
        return []

    boundaries = {0, len(text)}
    for flag in list(ai_sentences) + list(plagiarism_sentences):
        start = max(0, int(flag.get("start", 0)))
        end = min(len(text), int(flag.get("end", 0)))
        if end <= start:
            continue
        boundaries.add(start)
        boundaries.add(end)

    points = sorted(boundaries)
    segments: List[Dict] = []

    for index in range(len(points) - 1):
        start, end = points[index], points[index + 1]
        if end <= start:
            continue

        ai_hits = _merge_flags(ai_sentences, start, end)
        plag_hits = _merge_flags(plagiarism_sentences, start, end)

        ai_probability = 0.0
        is_ai_likely = False
        for flag in ai_hits:
            probability = float(flag.get("ai_probability", 0.0))
            if probability > ai_probability:
                ai_probability = probability
            if flag.get("is_ai_likely"):
                is_ai_likely = True

        plagiarism: Optional[Dict] = None
        if plag_hits:
            best = max(plag_hits, key=lambda f: float(f.get("score", 0.0)))
            plagiarism = {
                "score": float(best.get("score", 0.0)),
                "level": best.get("level", "low"),
                "source_document_id": best.get("source_document_id"),
                "source_document_name": best.get("source_document_name", "Unknown"),
                "source_text": best.get("source_text", ""),
            }

        segments.append(
            {
                "start": start,
                "end": end,
                "text": text[start:end],
                "ai_probability": round(ai_probability, 4),
                "is_ai_likely": is_ai_likely,
                "plagiarism": plagiarism,
            }
        )

    return segments
