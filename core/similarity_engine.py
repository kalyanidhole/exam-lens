"""Lexical/semantic cosine similarity with explicit, observable fallback."""
from functools import lru_cache
from threading import Lock
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.metrics.pairwise import cosine_similarity
from config import EMBEDDING_MODEL, MAX_QUESTIONS, SIMILARITY_THRESHOLDS
from utils.helpers import comparison_text, lexical_tokens

LEXICAL_STOP_WORDS = sorted({token for word in ENGLISH_STOP_WORDS for token in lexical_tokens(word)})


@lru_cache(maxsize=2)
def load_embedding_model(allow_download: bool = False):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(EMBEDDING_MODEL, device="cpu", local_files_only=not allow_download,
                               trust_remote_code=False)


class SimilarityEngine:
    def __init__(self, method: str = "tfidf", allow_download: bool = False, model=None):
        if method not in {"tfidf", "semantic"}:
            raise ValueError("Similarity method must be tfidf or semantic.")
        self.requested_method = method
        self.method = method
        self.warning = None
        self.model = model
        self._cache = {}
        self._lock = Lock()
        if method == "semantic" and self.model is None:
            try:
                self.model = load_embedding_model(allow_download)
            except Exception:
                self.method = "tfidf"
                self.warning = ("Semantic model unavailable. TF-IDF fallback is active. Install requirements-semantic.txt "
                                "and enable model download once with internet access, or pre-cache all-MiniLM-L6-v2.")

    def embeddings(self, texts: list[str]) -> np.ndarray:
        with self._lock:
            if len(self._cache) + len(texts) > 1500:
                self._cache.clear()
            missing = list(dict.fromkeys(t for t in texts if t not in self._cache))
            if missing:
                vectors = self.model.encode(missing, normalize_embeddings=True, show_progress_bar=False)
                self._cache.update(zip(missing, vectors))
            return np.asarray([self._cache[t] for t in texts])

    def matrix(self, left: list[str], right: list[str] | None = None) -> np.ndarray:
        same = right is None
        right = left if same else right
        if not left or not right:
            return np.zeros((len(left), len(right)))
        if self.method == "semantic":
            try:
                a = self.embeddings(left)
                b = a if same else self.embeddings(right)
                return np.clip(cosine_similarity(a, b), 0, 1)
            except Exception:
                self.method = "tfidf"
                self.warning = "Semantic encoding failed; analysis used the TF-IDF fallback."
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
