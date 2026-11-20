"""Transparent verb baseline and optional trusted-local supervised model."""
from functools import lru_cache
import re
from pathlib import Path
from config import BLOOM_LEVELS, MODEL_PATH

VERBS = {
    "Remember": ["define", "list", "name", "state", "identify", "recall", "enumerate", "label"],
    "Understand": ["explain", "describe", "summarize", "illustrate", "interpret", "discuss", "outline"],
    "Apply": ["calculate", "compute", "solve", "implement", "demonstrate", "use", "execute", "apply", "write"],
    "Analyze": ["compare", "contrast", "differentiate", "analyze", "analyse", "distinguish", "examine"],
    "Evaluate": ["justify", "evaluate", "assess", "critique", "recommend", "defend", "judge"],
    "Create": ["design", "develop", "construct", "propose", "formulate", "create", "devise"],
}


def classify_rule(text: str, verb_map: dict | None = None) -> dict:
    verb_map = verb_map or VERBS
    lower = text.lower()
    matches = [(m.start(), level, verb) for level, verbs in verb_map.items() for verb in verbs
               for m in re.finditer(r"\b" + re.escape(verb) + r"\b", lower)]
    matches.sort()
    if matches:
        position, level, verb = matches[0]
        levels = {m[1] for m in matches}
        indicator = "Moderate rule support" if position <= 25 and len(levels) == 1 else "Low rule support"
        rationale = f"Earliest action verb: '{verb}'. Matches: " + ", ".join(dict.fromkeys(m[2] for m in matches))
        rationale += ". Verb cues are a preliminary estimate; teacher review is required."
    elif re.match(r"\s*(?:what|who|when|where)\b", lower):
        level, indicator = "Remember", "Low rule support"
        rationale = "Recall-style question wording; no action verb matched. Teacher review required."
    else:
        level, indicator = "Understand", "Low rule support"
        rationale = "No configured action verb matched. Default estimate only; teacher review required."
    return {"level": level, "confidence": indicator, "probability": None, "method": "Verb baseline",
            "rationale": rationale, "predicted_level": level, "corrected": False}


@lru_cache(maxsize=2)
def load_local_model(path: str, modified_ns: int):
    # Only the fixed application-owned model path is used by the UI, never uploads.
    import joblib
    artifact = joblib.load(path)
    if artifact.get("labels") != BLOOM_LEVELS or "pipeline" not in artifact:
        raise ValueError("The local Bloom model has an incompatible format.")
    return artifact


def classify_questions(questions: list[dict], use_ml: bool = False, model_path: Path = MODEL_PATH) -> tuple[list[dict], list[str]]:
    artifact, warnings = None, []
    if use_ml:
        try:
            artifact = load_local_model(str(model_path), model_path.stat().st_mtime_ns)
        except Exception:
            warnings.append("No usable local ML classifier is available. Using the explainable verb baseline.")
    if artifact is None:
        return [dict(question_id=q["id"], **classify_rule(q["text"])) for q in questions], warnings
    pipeline = artifact["pipeline"]
    probabilities = pipeline.predict_proba([q["text"] for q in questions])
    results = []
    demo = artifact.get("demonstration_data", True)
    if demo:
        warnings.append("The ML classifier was trained on authored demonstration data; it is not academically validated.")
    for q, probs in zip(questions, probabilities):
        index = int(probs.argmax())
        level, probability = str(pipeline.classes_[index]), float(probs[index])
        results.append({"question_id": q["id"], "level": level, "predicted_level": level,
                        "confidence": f"{probability:.1%} (uncalibrated model probability)",
                        "probability": probability, "method": "TF-IDF + Logistic Regression",
                        "rationale": "Learned text features; probability is not validated confidence.", "corrected": False})
    return results, warnings
