import numpy as np
import pytest
from core.question_extractor import extract_questions
from core.similarity_engine import SimilarityEngine


def test_unique_pairs_sorted_no_self():
    questions = extract_questions("1. Define machine learning.\n2. Define machine learning!\n3. Explain machine learning.\n4. Describe butterfly wings.")
    pairs = SimilarityEngine().find_duplicates(questions, 0.2)
    assert pairs[0]["score"] == 1
    assert pairs[0]["kind"] == "Exact text match"
    assert all(p["question_a"] != p["question_b"] for p in pairs)
    assert len({(p["question_a"], p["question_b"]) for p in pairs}) == len(pairs)
    assert [p["score"] for p in pairs] == sorted([p["score"] for p in pairs], reverse=True)


def test_legacy_method_uses_local_tfidf():
    engine = SimilarityEngine("semantic")
    assert engine.method == "tfidf"
    assert "New comparisons use local TF-IDF" in engine.warning
    assert engine.matrix(["Define AI", "Define AI"])[0, 1] == pytest.approx(1)


def test_empty_vocabulary_and_single_question():
    engine = SimilarityEngine()
    assert engine.matrix(["!!!", "???"]).sum() == 0
    assert engine.matrix([], ["AI"]).shape == (0, 1)
    assert engine.find_duplicates(extract_questions("1. Define AI")) == []


def test_lexical_matrix_is_symmetric_and_cross_comparison_matches():
    engine = SimilarityEngine()
    texts = ["Explain machine learning", "Explain machine learning", "Describe butterfly wings"]
    scores = engine.matrix(texts)
    assert np.allclose(scores, scores.T)
    assert np.allclose(np.diag(scores), 1)
    assert scores[0, 1] == pytest.approx(1)
    assert scores[0, 2] == pytest.approx(0)
    assert engine.matrix(texts[:1], texts[1:])[0, 0] == pytest.approx(1)


def test_threshold_bounds(sample_questions):
    with pytest.raises(ValueError):
        SimilarityEngine().find_duplicates(sample_questions, 2)


def test_unsupported_method_is_rejected():
    with pytest.raises(ValueError, match="Only TF-IDF"):
        SimilarityEngine("unknown")
