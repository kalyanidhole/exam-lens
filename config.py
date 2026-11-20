"""Local, deliberately conservative MVP defaults."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "database" / "examlens.sqlite3"
MODEL_PATH = ROOT / "ml" / "models" / "bloom.joblib"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_TEXT_CHARS = 200_000
MAX_QUESTION_CHARS = 5_000
MAX_QUESTIONS = 200
MAX_UNITS = 100
MAX_TOPICS_PER_UNIT = 50
MAX_SYLLABUS_TOPICS = 500
BLOOM_LEVELS = ["Remember", "Understand", "Apply", "Analyze", "Evaluate", "Create"]
UNASSIGNED = "Unassigned / Needs Review"
SIMILARITY_THRESHOLDS = {"tfidf": 0.70, "semantic": 0.80}
MAPPING_THRESHOLDS = {"tfidf": 0.14, "semantic": 0.35}
QUALITY_WEIGHTS = {"coverage": 30, "mapping": 20, "uniqueness": 20,
                   "unit_balance": 10, "cognitive_balance": 10, "marks": 10}
