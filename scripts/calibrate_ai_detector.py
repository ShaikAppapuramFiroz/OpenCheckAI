"""
Fit the AI-authorship estimator's combination weights.

The detector produces several genuine but individually noisy signals:
classifier probability, perplexity, burstiness and entropy.  This script
scores the labelled calibration set (built by ``build_calibration_set.py``),
fits a logistic regression on those signals and writes the coefficients to
``backend/ai_calibration.json`` so the backend can apply them at runtime.

Run:  python3 scripts/calibrate_ai_detector.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from backend.ai_detector import AIDetector
from backend.similarity import split_sentences_with_offsets

CALIBRATION = BASE_DIR / "data" / "calibration.json"
OUTPUT = BASE_DIR / "backend" / "ai_calibration.json"


def features(detector: AIDetector, text: str) -> np.ndarray:
    """Feature vector for one document.

    The features are computed on *context windows* rather than on isolated
    sentences: the classifier was trained on whole passages, so scoring a
    single short sentence puts it far outside its training distribution and
    produces meaningless numbers.
    """
    sentences = split_sentences_with_offsets(text)
    if not sentences:
        return np.zeros(4, dtype=float)

    windows = detector._context_windows(sentences)
    window_probabilities = [detector._predict(chunk) for _, _, chunk in windows]
    classifier_prob = detector._weighted_probability(windows, window_probabilities)

    perplexity = detector._calculate_perplexity(text)
    log_perplexity = math.log(perplexity) if perplexity > 0 else 0.0

    burstiness = detector._calculate_burstiness([s for s, _, _ in sentences])
    entropy = detector._calculate_entropy(text)

    return np.array(
        [classifier_prob, log_perplexity, burstiness, entropy], dtype=float
    )


def main() -> None:
    records = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    detector = AIDetector()
    if not detector.is_ready():
        raise SystemExit("The AI detection model could not be loaded.")

    X = []
    y = []
    for index, record in enumerate(records):
        X.append(features(detector, record["text"]))
        y.append(1 if record["label"] == "ai" else 0)
        if (index + 1) % 25 == 0:
            print(f"  scored {index + 1}/{len(records)}", flush=True)

    X = np.vstack(X)
    y = np.array(y)

    model = LogisticRegression(max_iter=2000, C=1.0)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=7)
    probabilities = cross_val_predict(
        model, X, y, cv=cv, method="predict_proba"
    )[:, 1]
    print(f"cross-validated AUC : {roc_auc_score(y, probabilities):.4f}")
    print(f"cross-validated acc : {accuracy_score(y, probabilities >= 0.5):.4f}")

    model.fit(X, y)
    names = ["classifier_prob", "log_perplexity", "burstiness", "entropy"]
    print("coefficients:")
    for name, value in zip(names, model.coef_[0]):
        print(f"  {name:18s} {value:+.4f}")
    print(f"intercept {model.intercept_[0]:+.4f}")

    payload = {
        "feature_names": names,
        "coefficients": [float(v) for v in model.coef_[0]],
        "intercept": float(model.intercept_[0]),
        "training_samples": int(len(y)),
        "cross_validated_auc": float(roc_auc_score(y, probabilities)),
        "cross_validated_accuracy": float(accuracy_score(y, probabilities >= 0.5)),
        "note": (
            "Logistic regression fitted on the labelled calibration set in "
            "data/calibration.json. See scripts/build_calibration_set.py and "
            "scripts/calibrate_ai_detector.py."
        ),
    }
    OUTPUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {OUTPUT}")


if __name__ == "__main__":
    main()
