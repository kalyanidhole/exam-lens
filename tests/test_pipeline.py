from core.pipeline import run_analysis
from core.similarity_engine import SimilarityEngine


def test_runtime_fallback_uses_consistent_thresholds(sample_questions, sample_units):
    class Encoder:
        def encode(self, *args, **kwargs):
            raise RuntimeError("offline runtime failure")
    result = run_analysis(sample_questions, sample_units, engine=SimilarityEngine("semantic", model=Encoder()),
                          duplicate_threshold=0.8, mapping_threshold=0.35)
    assert result["settings"]["method"] == "tfidf"
    assert result["settings"]["duplicate_threshold"] == 0.7
    assert result["settings"]["mapping_threshold"] == 0.14
    assert result["warnings"]
