"""Train a reproducible demonstration classifier; report measured holdout results."""
import argparse
import json
from pathlib import Path
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix, classification_report
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from config import BLOOM_LEVELS, ROOT, MODEL_PATH


def train_model(csv_path: Path, output_path: Path, demonstration_data: bool = True) -> dict:
    frame = pd.read_csv(csv_path, keep_default_na=False)
    if not {"text", "label"}.issubset(frame.columns):
        raise ValueError("Training CSV must contain text and label columns.")
    frame["text"] = frame["text"].astype(str).str.strip()
    frame["label"] = frame["label"].astype(str).str.strip()
    if frame["text"].eq("").any() or not set(frame["label"]).issubset(BLOOM_LEVELS):
        raise ValueError("Every row needs nonempty text and a valid Bloom label.")
    normalized = frame["text"].str.lower().str.replace(r"\W+", " ", regex=True).str.strip()
    if frame.assign(normalized=normalized).groupby("normalized")["label"].nunique().max() > 1:
        raise ValueError("Identical training texts have conflicting labels.")
    frame = frame.loc[~normalized.duplicated()].copy()
    counts = frame["label"].value_counts()
    if set(counts.index) != set(BLOOM_LEVELS) or counts.min() < 5 or len(frame) < 36:
        raise ValueError("Insufficient labeled data: provide all six levels with at least five distinct examples each and 36 rows overall. Use the verb baseline meanwhile.")
    train, test = train_test_split(frame, test_size=max(6, round(len(frame) * 0.25)), stratify=frame["label"], random_state=42)
    pipeline = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
                         ("classifier", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))])
    pipeline.fit(train["text"], train["label"])
    predicted = pipeline.predict(test["text"])
    precision, recall, f1, _ = precision_recall_fscore_support(test["label"], predicted, average="macro", zero_division=0)
    metrics = {"accuracy": float(accuracy_score(test["label"], predicted)), "precision_macro": float(precision),
               "recall_macro": float(recall), "f1_macro": float(f1), "train_size": len(train), "test_size": len(test),
               "labels": BLOOM_LEVELS, "confusion_matrix": confusion_matrix(test["label"], predicted, labels=BLOOM_LEVELS).tolist(),
               "classification_report": classification_report(test["label"], predicted, labels=BLOOM_LEVELS, output_dict=True, zero_division=0),
               "demonstration_data": demonstration_data, "seed": 42,
               "limitation": "Small authored demonstration dataset, not an independently validated academic corpus. Holdout metrics do not establish real-world validity."}
    # Evaluate on held-out examples first; refit the deployed artifact on all available examples.
    pipeline.fit(frame["text"], frame["label"])
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "labels": BLOOM_LEVELS, "metrics": metrics,
                 "demonstration_data": demonstration_data}, output_path)
    output_path.with_suffix(".metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "bloom_training_data.csv")
    parser.add_argument("--output", type=Path, default=MODEL_PATH)
    args = parser.parse_args()
    try:
        metrics = train_model(args.data, args.output)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Training failed: {exc}\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
