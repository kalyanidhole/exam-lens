"""Download the optional public MiniLM model; no documents are transmitted."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import EMBEDDING_MODEL
from core.similarity_engine import load_embedding_model


def main():
    try:
        model = load_embedding_model(allow_download=True)
    except Exception as exc:
        print(f"MiniLM could not be cached ({type(exc).__name__}). Check optional dependencies, network and cache permissions. TF-IDF remains available.", file=sys.stderr)
        return 1
    print(f"Cached {EMBEDDING_MODEL} on CPU; embedding dimension: {model.get_sentence_embedding_dimension()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
