import numpy as np
import pytest
import core.similarity_engine as similarity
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


def test_fallback(monkeypatch):
    def unavailable(*args):
        raise OSError("offline")
    monkeypatch.setattr(similarity, "load_embedding_model", unavailable)
    engine = SimilarityEngine("semantic")
    assert engine.method == "tfidf"
    assert "fallback" in engine.warning
    assert engine.matrix(["Define AI", "Define AI"])[0, 1] == pytest.approx(1)


def test_empty_vocabulary_and_single_question():
    engine = SimilarityEngine()
    assert engine.matrix(["!!!", "???"]).sum() == 0
    assert engine.matrix([], ["AI"]).shape == (0, 1)
    assert engine.find_duplicates(extract_questions("1. Define AI")) == []


def test_embedding_cache_and_encoding_fallback():
    class Encoder:
        calls = 0
        def encode(self, texts, **kwargs):
            self.calls += 1
            return np.array([[1., len(t) / 100] for t in texts])
    encoder = Encoder()
    engine = SimilarityEngine("semantic", model=encoder)
    first = engine.matrix(["Explain AI", "Define AI"])
    assert first.shape == (2, 2)
    engine.matrix(["Define AI", "Explain AI"])
    assert encoder.calls == 1
    class Broken:
        def encode(self, *args, **kwargs):
            raise RuntimeError("failed")
    engine = SimilarityEngine("semantic", model=Broken())
    assert engine.matrix(["AI basics", "AI basics"])[0, 1] == pytest.approx(1)
    assert engine.method == "tfidf"


def test_threshold_bounds(sample_questions):
    with pytest.raises(ValueError):
        SimilarityEngine().find_duplicates(sample_questions, 2)


def test_cache_eviction_keeps_current_request():
    class Encoder:
        def encode(self, texts, **kwargs):
            return np.ones((len(texts), 3))
    engine = SimilarityEngine("semantic", model=Encoder())
    engine._cache = {f"text {i}": np.ones(3) for i in range(1500)}
    matrix = engine.matrix(["text 1", "new text"])
    assert engine.method == "semantic"
    assert matrix.shape == (2, 2)
    assert len(engine._cache) == 2
