"""Explicit opt-in test: cached model only; never downloads."""
import os
import pytest
from core.similarity_engine import SimilarityEngine


@pytest.mark.semantic
@pytest.mark.skipif(os.environ.get("RUN_SEMANTIC") != "1", reason="Set RUN_SEMANTIC=1 after installing and caching MiniLM")
def test_real_minilm_paraphrases():
    engine = SimilarityEngine("semantic", allow_download=False)
    assert engine.method == "semantic", engine.warning
    scores = engine.matrix(["Explain the advantages of machine learning."],
                           ["Describe the main benefits of machine learning.", "Describe the lifecycle of a butterfly."])[0]
    assert scores[0] > 0.8
    assert scores[0] > scores[1]
