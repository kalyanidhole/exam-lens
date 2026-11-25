"""Local TF-IDF cosine similarity and exact duplicate detection."""
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity
from config import MAX_QUESTIONS, SIMILARITY_THRESHOLDS
from utils.helpers import comparison_text, lexical_tokens

LEXICAL_STOP_WORDS = sorted({token for word in ENGLISH_STOP_WORDS for token in lexical_tokens(word)})


class SimilarityEngine:
    def __init__(self, method: str = "tfidf"):
        # Older saved sessions may still record the removed matching method.
        if method not in {"tfidf", "semantic"}:
            raise ValueError("Only TF-IDF matching is supported.")
        self.requested_method = method
        self.method = "tfidf"
        self.warning = None
        if method != "tfidf":
            self.warning = "This saved analysis used a removed matching method. New comparisons use local TF-IDF."

    def matrix(self, left: list[str], right: list[str] | None = None) -> np.ndarray:
        same = right is None
        right = left if same else right
        if not left or not right:
            return np.zeros((len(left), len(right)))
        try:
            corpus = left if same else left + right
            vectors = TfidfVectorizer(tokenizer=lexical_tokens, token_pattern=None, lowercase=False,
                                     stop_words=LEXICAL_STOP_WORDS, ngram_range=(1, 2), sublinear_tf=True).fit_transform(corpus)
            return np.clip(cosine_similarity(vectors[:len(left)], vectors[:len(left)] if same else vectors[len(left):]), 0, 1)
        except ValueError:  # Punctuation-only or empty vocabulary.
            return np.zeros((len(left), len(right)))

    def find_duplicates(self, questions: list[dict], threshold: float | None = None) -> list[dict]:
        if len(questions) > MAX_QUESTIONS:
            raise ValueError(f"Pairwise comparisons are limited to {MAX_QUESTIONS} questions.")
        if threshold is not None and not 0 <= threshold <= 1:
            raise ValueError("Similarity threshold must be between 0 and 1.")
        scores = self.matrix([q["text"] for q in questions])
        threshold = SIMILARITY_THRESHOLDS[self.method] if threshold is None else threshold
        pairs = []
        for i in range(len(questions)):
            for j in range(i + 1, len(questions)):
                exact = comparison_text(questions[i]["text"]) == comparison_text(questions[j]["text"])
                score = 1.0 if exact else float(scores[i, j])
                if exact or score >= threshold:
                    pairs.append({"question_a": questions[i]["id"], "question_b": questions[j]["id"],
                                  "score": score, "kind": "Exact text match" if exact else "Potential similarity",
                                  "method": self.method, "status": "Pending review"})
        return sorted(pairs, key=lambda p: (-p["score"], p["question_a"], p["question_b"]))
