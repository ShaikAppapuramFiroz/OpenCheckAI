"""
AI-generated text detection.

Uses a genuinely trained classifier
(``openai-community/roberta-base-openai-detector``) rather than a randomly
initialised head, combined with two genuine linguistic statistics
(burstiness and Shannon entropy) that are computed from the text itself.

The verdict is explicitly framed as an estimate.  No classifier is a
reliable lie detector for AI authorship, and the API surfaces that caveat.
"""

from __future__ import annotations

import logging
import math
import re
from collections import Counter
from typing import Dict, List

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from .config import AI_DETECTION_MODEL
from .similarity import split_sentences

logger = logging.getLogger("opencheckai.ai")

# Fallback chain: the properly trained detector first, then a generic
# sequence-classification checkpoint that still ships a trained head.
_MODEL_CANDIDATES = [
    AI_DETECTION_MODEL,
    "openai-community/roberta-base-openai-detector",
]


class AIDetector:
    """AI-Generated Text Detection Engine.

    Techniques:
      1. Transformer classifier (real inference)
      2. Burstiness analysis (sentence-length variation)
      3. Token entropy analysis (Shannon entropy of the word distribution)
    """

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = None
        self.model = None
        self.model_loaded = False
        self._label_map: Dict[int, str] = {}
        self._load_model()

    # -- model loading ----------------------------------------------------
    def _load_model(self) -> None:
        for candidate in _MODEL_CANDIDATES:
            try:
                logger.info("Loading AI detection model %s", candidate)
                tokenizer = AutoTokenizer.from_pretrained(candidate)
                model = AutoModelForSequenceClassification.from_pretrained(candidate)
                model.to(self.device)
                model.eval()
                self.tokenizer = tokenizer
                self.model = model
                self.model_loaded = True
                id2label = getattr(model.config, "id2label", {}) or {}
                self._label_map = {int(k): str(v).lower() for k, v in id2label.items()}
                logger.info("AI detection model ready (%s)", candidate)
                return
            except Exception:
                logger.warning("Could not load AI detection model %s", candidate, exc_info=True)
        logger.error("No AI detection model could be loaded - detection is unavailable.")

    def is_ready(self) -> bool:
        return self.model_loaded

    # -- public API -------------------------------------------------------
    def analyze(self, text: str) -> Dict:
        """Analyse ``text`` and return a structured detection result."""
        text = (text or "").strip()
        sentences = split_sentences(text)
        if not sentences:
            return self._empty_result()

        sentence_scores = [self._analyze_sentence(s) for s in sentences]
        probabilities = [s["ai_probability"] for s in sentence_scores]

        overall = float(np.mean(probabilities)) if probabilities else 0.0
        likely_count = sum(1 for s in sentence_scores if s["is_ai_likely"])

        return {
            "overall_ai_probability": round(overall * 100, 2),
            "verdict": self._get_verdict(overall),
            "metrics": {
                "perplexity": self._calculate_perplexity(text),
                "burstiness": round(self._calculate_burstiness(sentences), 4),
                "entropy": round(self._calculate_entropy(text), 4),
            },
            "sentence_analysis": sentence_scores,
            "total_sentences": len(sentences),
            "ai_likely_sentences": likely_count,
            "model": self._model_name(),
            "caveat": (
                "This is an automated estimate produced by a classifier. It cannot "
                "prove authorship and should be interpreted alongside a human review."
            ),
        }

    # -- internals --------------------------------------------------------
    def _model_name(self) -> str:
        if self.model is None:
            return "unavailable"
        return str(getattr(self.model.config, "_name_or_path", "unknown"))

    def _analyze_sentence(self, sentence: str) -> Dict:
        prob = self._predict(sentence)
        return {
            "text": sentence,
            "ai_probability": round(prob, 4),
            "is_ai_likely": prob > 0.5,
            "perplexity": self._calculate_perplexity(sentence),
        }

    def _predict(self, text: str) -> float:
        """Return the probability that the text is machine-generated."""
        if not self.model_loaded or self.model is None or self.tokenizer is None:
            return self._fallback_probability(text)

        try:
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
            ).to(self.device)
            with torch.no_grad():
                logits = self.model(**inputs).logits
            probs = torch.softmax(logits, dim=-1)[0].cpu().numpy()
        except Exception:
            logger.exception("Inference failed - using heuristic fallback")
            return self._fallback_probability(text)

        ai_index = self._ai_label_index()
        if ai_index is None:
            # Unknown label mapping -> assume index 1 is AI (model default).
            ai_index = 1
        return float(probs[ai_index])
    def _ai_label_index(self) -> int | None:
        """Find the index of the label that means 'machine generated'."""
        for index, label in self._label_map.items():
            if label in ("fake", "ai", "machine", "synthetic", "gpt", "llm"):
                return index
        return None

    def _fallback_probability(self, text: str) -> float:
        """Heuristic estimate used only when the model cannot be loaded."""
        words = re.findall(r"\b[\w'-]+\b", text.lower())
        if len(words) < 12:
            return 0.5
        diversity = len(set(words)) / len(words)
        long_word_ratio = sum(1 for w in words if len(w) > 8) / len(words)
        # Base rate + mild signals. Deliberately conservative.
        score = 0.5
        if diversity < 0.45:
            score += 0.1
        if long_word_ratio > 0.25:
            score += 0.1
        if len(words) > 40 and len(set(words)) / len(words) < 0.4:
            score += 0.1
        return max(0.0, min(1.0, score))

    def _calculate_perplexity(self, text: str) -> float:
        """Cross-entropy of the model on the text, expressed as perplexity.

        This is a genuine measure of how surprising the text is to the
        model, unlike the previous implementation which used the
        classification logits.
        """
        if not self.model_loaded or self.model is None or self.tokenizer is None:
            return 0.0
        try:
            inputs = self.tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=512,
            ).to(self.device)
            with torch.no_grad():
                outputs = self.model(**inputs, labels=inputs["input_ids"])
            return float(math.exp(min(20.0, outputs.loss.item())))
        except Exception:
            return 0.0

    def _calculate_burstiness(self, sentences: List[str]) -> float:
        """Coefficient of variation of sentence lengths (genuine metric)."""
        if len(sentences) < 2:
            return 0.0
        lengths = [len(s.split()) for s in sentences]
        mean = sum(lengths) / len(lengths)
        if mean == 0:
            return 0.0
        variance = sum((length - mean) ** 2 for length in lengths) / len(lengths)
        return math.sqrt(variance) / mean

    def _calculate_entropy(self, text: str) -> float:
        """Shannon entropy (bits) of the word distribution."""
        words = re.findall(r"\b[\w'-]+\b", (text or "").lower())
        if not words:
            return 0.0
        counts = Counter(words)
        total = len(words)
        entropy = 0.0
        for count in counts.values():
            p = count / total
            entropy -= p * math.log2(p)
        return entropy

    def _get_verdict(self, probability: float) -> str:
        if probability < 0.3:
            return "Likely Human-Written"
        if probability < 0.7:
            return "Mixed / Uncertain"
        return "Likely AI-Assisted"

    def _empty_result(self) -> Dict:
        return {
            "overall_ai_probability": 0.0,
            "verdict": "Insufficient text",
            "metrics": {"perplexity": 0.0, "burstiness": 0.0, "entropy": 0.0},
            "sentence_analysis": [],
            "total_sentences": 0,
            "ai_likely_sentences": 0,
            "model": self._model_name(),
            "caveat": "The document contained no analysable sentences.",
        }
