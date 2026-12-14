"""
AI-generated text detection.

Three genuine signals are combined:

1.  A transformer classifier (``openai-community/roberta-base-openai-detector``)
    applied to *context windows* rather than to isolated sentences.  The
    classifier was trained on whole passages, so scoring a single short
    sentence puts it far outside its training distribution and produces
    meaningless numbers (a one-word heading comes out at 99.9% "fake").
2.  Perplexity under a causal language model (``distilgpt2``).  This is a
    genuine measure of how predictable the text is; machine-written prose is
    typically more predictable than human writing.
3.  Burstiness (the variation in sentence lengths) and the Shannon entropy
    of the word distribution - both computed from the text itself.

The three signals are individually noisy, so they are combined with a
logistic regression whose coefficients were fitted on a labelled calibration
set (human public-domain books vs. machine-generated passages).  The fitted
coefficients live in ``backend/ai_calibration.json``.

The verdict is explicitly framed as an estimate.  No classifier is a
reliable lie detector for AI authorship, and the API surfaces that caveat.
"""

from __future__ import annotations

import json
import logging
import math
import re
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoModelForSequenceClassification,
    AutoTokenizer,
)

from .config import (
    AI_DETECTION_MODEL,
    AI_MIN_DOCUMENT_CHARS,
    AI_MIN_SENTENCE_WORDS,
    AI_OVERALL_HIGH_THRESHOLD,
    AI_OVERALL_MIXED_THRESHOLD,
    AI_PERPLEXITY_ENABLED,
    AI_PERPLEXITY_MAX_TOKENS,
    AI_PERPLEXITY_MODEL,
    AI_SENTENCE_THRESHOLD,
    AI_WINDOW_SENTENCES,
)
from .similarity import split_sentences_with_offsets

logger = logging.getLogger("opencheckai.ai")

# Fallback chain: the properly trained detector first, then a generic
# sequence-classification checkpoint that still ships a trained head.
_MODEL_CANDIDATES = [
    AI_DETECTION_MODEL,
    "openai-community/roberta-base-openai-detector",
]

_CALIBRATION_PATH = Path(__file__).resolve().parent / "ai_calibration.json"


class AIDetector:
    """AI-Generated Text Detection Engine.

    Techniques:
      1. Transformer classifier over context windows (real inference)
      2. Causal-LM perplexity (real inference)
      3. Burstiness analysis (sentence-length variation)
      4. Token entropy analysis (Shannon entropy of the word distribution)
    """

    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = None
        self.model = None
        self.model_loaded = False
        self._label_map: Dict[int, str] = {}
        # The perplexity model is a *causal* LM and is only needed for the
        # perplexity metric, so it is loaded lazily to keep the memory
        # footprint of a plain detection request low.
        self._lm_tokenizer = None
        self._lm_model = None
        self._lm_attempted = False
        self._calibration = self._load_calibration()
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

    # -- calibration ------------------------------------------------------
    @staticmethod
    def _load_calibration() -> Optional[Dict]:
        """Load the fitted combination weights, if they are available."""
        try:
            if not _CALIBRATION_PATH.exists():
                logger.warning(
                    "No calibration file at %s - falling back to the raw "
                    "classifier probability.",
                    _CALIBRATION_PATH,
                )
                return None
            data = json.loads(_CALIBRATION_PATH.read_text(encoding="utf-8"))
            if not data.get("coefficients"):
                return None
            return data
        except Exception:
            logger.warning("Could not read the AI calibration file", exc_info=True)
            return None

    # -- public API -------------------------------------------------------
    def analyze(self, text: str) -> Dict:
        """Analyse ``text`` and return a structured detection result."""
        text = text or ""
        stripped = text.strip()
        sentences = split_sentences_with_offsets(text)
        if not sentences:
            return self._empty_result()

        # The detector is only meaningful on a reasonably sized body of text;
        # below that the verdict would be noise.
        if len(stripped) < AI_MIN_DOCUMENT_CHARS:
            result = self._empty_result()
            result["verdict"] = "Insufficient text for a reliable estimate"
            result["caveat"] = (
                f"At least {AI_MIN_DOCUMENT_CHARS} characters are needed before the "
                "AI-authorship estimate becomes meaningful."
            )
            return result

        # ------------------------------------------------------------------
        # 1. Classifier over context windows
        # ------------------------------------------------------------------
        windows = self._context_windows(sentences)
        window_probabilities = [self._predict(chunk) for _, _, chunk in windows]

        sentence_scores = self._attribute_to_sentences(
            sentences, windows, window_probabilities
        )

        classifier_probability = self._weighted_probability(
            windows, window_probabilities
        )

        # ------------------------------------------------------------------
        # 2. Linguistic metrics
        # ------------------------------------------------------------------
        perplexity = self._calculate_perplexity(text)
        burstiness = self._calculate_burstiness([s for s, _, _ in sentences])
        entropy = self._calculate_entropy(text)

        # ------------------------------------------------------------------
        # 3. Calibrated combination
        # ------------------------------------------------------------------
        overall = self._combine(
            classifier_probability=classifier_probability,
            perplexity=perplexity,
            burstiness=burstiness,
            entropy=entropy,
        )

        eligible = [s for s in sentence_scores if s["eligible"]]
        likely_count = sum(1 for s in eligible if s["is_ai_likely"])

        return {
            "overall_ai_probability": round(overall * 100, 2),
            "verdict": self._get_verdict(overall),
            "metrics": {
                "perplexity": round(perplexity, 2),
                "burstiness": round(burstiness, 4),
                "entropy": round(entropy, 4),
                "classifier_signal": round(classifier_probability, 4),
            },
            "sentence_analysis": [
                {k: v for k, v in s.items() if k != "eligible"}
                for s in sentence_scores
            ],
            "total_sentences": len(sentences),
            "ai_likely_sentences": likely_count,
            "analyzed_sentences": len(eligible),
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

    @staticmethod
    def _context_windows(
        sentences: Sequence[Tuple[str, int, int]],
    ) -> List[Tuple[int, int, str]]:
        """Group the sentences into overlapping context windows.

        Each window holds ``AI_WINDOW_SENTENCES`` sentences and the windows
        advance one sentence at a time, so every sentence is covered by
        several windows.
        """
        windows: List[Tuple[int, int, str]] = []
        size = max(1, AI_WINDOW_SENTENCES)
        for start in range(0, len(sentences)):
            group = sentences[start : start + size]
            if not group:
                break
            chunk = " ".join(sentence for sentence, _, _ in group)
            windows.append((group[0][1], group[-1][2], chunk))
            if start + size >= len(sentences):
                break
        return windows

    @staticmethod
    def _weighted_probability(
        windows: Sequence[Tuple[int, int, str]],
        probabilities: Sequence[float],
    ) -> float:
        """Character-weighted mean of the per-window probabilities."""
        total = 0
        weighted = 0.0
        for (start, end, _), probability in zip(windows, probabilities):
            length = max(1, end - start)
            weighted += length * probability
            total += length
        return weighted / total if total else 0.0

    def _attribute_to_sentences(
        self,
        sentences: Sequence[Tuple[str, int, int]],
        windows: Sequence[Tuple[int, int, str]],
        window_probabilities: Sequence[float],
    ) -> List[Dict]:
        """Give every sentence the probability of the windows it belongs to.

        Sentences that are too short to carry a reliable signal (headings,
        labels, single words) are still reported, but they are marked as
        ineligible: they are never flagged as AI-written and they do not
        contribute to the document-level figure.
        """
        results: List[Dict] = []
        for sentence, start, end in sentences:
            total = 0
            weighted = 0.0
            for (w_start, w_end, _), probability in zip(windows, window_probabilities):
                overlap = min(end, w_end) - max(start, w_start)
                if overlap <= 0:
                    continue
                weighted += overlap * probability
                total += overlap
            probability = weighted / total if total else 0.0
            words = len(re.findall(r"\b[\w'-]+\b", sentence))
            eligible = words >= AI_MIN_SENTENCE_WORDS
            results.append(
                {
                    "text": sentence,
                    "start": start,
                    "end": end,
                    "ai_probability": round(probability, 4),
                    "is_ai_likely": bool(eligible and probability >= AI_SENTENCE_THRESHOLD),
                    "word_count": words,
                    "eligible": eligible,
                }
            )
        return results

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

    def _ai_label_index(self) -> Optional[int]:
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

    # -- perplexity model -------------------------------------------------
    def _load_perplexity_model(self) -> bool:
        """Load the causal LM used for the perplexity metric (lazily)."""
        if self._lm_attempted:
            return self._lm_model is not None
        self._lm_attempted = True
        if not AI_PERPLEXITY_ENABLED:
            return False
        try:
            logger.info("Loading perplexity model %s", AI_PERPLEXITY_MODEL)
            tokenizer = AutoTokenizer.from_pretrained(AI_PERPLEXITY_MODEL)
            model = AutoModelForCausalLM.from_pretrained(AI_PERPLEXITY_MODEL)
            model.to(self.device)
            model.eval()
            if tokenizer.pad_token is None:
                tokenizer.pad_token = tokenizer.eos_token
            self._lm_tokenizer = tokenizer
            self._lm_model = model
            logger.info("Perplexity model ready")
            return True
        except Exception:
            logger.warning("Could not load perplexity model", exc_info=True)
            return False

    def _calculate_perplexity(self, text: str) -> float:
        """Perplexity of ``text`` under a causal language model.

        This is a genuine measure of how surprising the text is to the
        model.  The previous implementation fed the *sequence
        classification* model its own input as labels, which always
        raised and therefore always reported ``0.0``.
        """
        if not text or not text.strip():
            return 0.0
        if not self._load_perplexity_model():
            return 0.0
        try:
            inputs = self._lm_tokenizer(
                text,
                return_tensors="pt",
                truncation=True,
                max_length=AI_PERPLEXITY_MAX_TOKENS,
            )
            input_ids = inputs["input_ids"].to(self.device)
            if input_ids.shape[1] < 2:
                return 0.0
            with torch.no_grad():
                outputs = self._lm_model(input_ids, labels=input_ids)
            loss = float(outputs.loss.item())
            return float(math.exp(min(20.0, loss)))
        except Exception:
            logger.exception("Perplexity calculation failed")
            return 0.0

    # -- combination ------------------------------------------------------
    def _combine(
        self,
        classifier_probability: float,
        perplexity: float,
        burstiness: float,
        entropy: float,
    ) -> float:
        """Combine the signals into a single probability.

        With fitted calibration coefficients this is a logistic regression;
        without them it falls back to the raw classifier probability.
        """
        log_perplexity = math.log(perplexity) if perplexity > 0 else 0.0
        features = [classifier_probability, log_perplexity, burstiness, entropy]

        calibration = self._calibration
        if not calibration:
            return max(0.0, min(1.0, classifier_probability))

        try:
            coefficients = calibration["coefficients"]
            intercept = float(calibration.get("intercept", 0.0))
            z = intercept + sum(
                float(c) * float(f) for c, f in zip(coefficients, features)
            )
            return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
        except Exception:
            logger.warning("AI calibration could not be applied", exc_info=True)
            return max(0.0, min(1.0, classifier_probability))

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
        if probability < AI_OVERALL_MIXED_THRESHOLD:
            return "Likely Human-Written"
        if probability < AI_OVERALL_HIGH_THRESHOLD:
            return "Mixed / Uncertain"
        return "Likely AI-Assisted"

    def _empty_result(self) -> Dict:
        return {
            "overall_ai_probability": 0.0,
            "verdict": "Insufficient text",
            "metrics": {
                "perplexity": 0.0,
                "burstiness": 0.0,
                "entropy": 0.0,
                "classifier_signal": 0.0,
            },
            "sentence_analysis": [],
            "total_sentences": 0,
            "ai_likely_sentences": 0,
            "analyzed_sentences": 0,
            "model": self._model_name(),
            "caveat": "The document contained no analysable sentences.",
        }
