import pandas as pd
import pytest
from core.bloom_classifier import classify_rule, classify_questions
from ml.train_model import train_model
from config import ROOT


@pytest.mark.parametrize("text,level", [("Define machine learning", "Remember"), ("Explain supervised learning", "Understand"),
    ("Calculate information gain", "Apply"), ("Compare decision trees and random forests", "Analyze"),
    ("Justify the selection of an algorithm", "Evaluate"), ("Design a machine learning pipeline", "Create")])
def test_rules(text, level):
    result = classify_rule(text)
    assert result["level"] == level
    assert result["probability"] is None
    assert "preliminary" in result["rationale"]


def test_custom_verbs_and_uncertainty():
    assert classify_rule("Derive a new architecture", {"Create": ["derive"]})["level"] == "Create"
    assert classify_rule("A topic with no action cue")["confidence"] == "Low rule support"
    assert classify_rule("Explain a design pattern")["level"] == "Understand"


def test_missing_model_fallback(sample_questions, tmp_path):
    results, warnings = classify_questions(sample_questions, True, tmp_path / "missing.joblib")
    assert results[0]["method"] == "Verb baseline"
    assert warnings


def test_train_and_predict(sample_questions, tmp_path):
    output = tmp_path / "bloom.joblib"
    metrics = train_model(ROOT / "data/bloom_training_data.csv", output)
    assert 0 <= metrics["accuracy"] <= 1
    assert metrics["train_size"] + metrics["test_size"] == 90
    assert len(metrics["confusion_matrix"]) == 6
    assert output.with_suffix(".metrics.json").exists()
    result, warnings = classify_questions(sample_questions, True, output)
    assert result[0]["method"] == "TF-IDF + Logistic Regression"
    assert 0 < result[0]["probability"] < 1
    assert "demonstration" in warnings[0]


def test_insufficient_and_invalid_training(tmp_path):
    path = tmp_path / "data.csv"
    pd.DataFrame({"text": ["Define AI"], "label": ["Remember"]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Insufficient"):
        train_model(path, tmp_path / "m.joblib")
    pd.DataFrame({"text": ["Define AI"], "label": ["Impossible"]}).to_csv(path, index=False)
    with pytest.raises(ValueError, match="valid Bloom"):
        train_model(path, tmp_path / "m.joblib")
