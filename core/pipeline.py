"""One analysis representation used by the UI, database and all exports."""
from uuid import uuid4
from core.bloom_classifier import classify_questions
from core.question_extractor import validate_questions
from core.quality_analyzer import analyze_quality
from core.similarity_engine import SimilarityEngine
from config import SIMILARITY_THRESHOLDS, MAPPING_THRESHOLDS
from core.syllabus_mapper import map_questions
from utils.helpers import utc_now


def run_analysis(questions, units, document_name="Question paper", syllabus_name="Syllabus",
                 engine=None, use_ml=False, duplicate_threshold=None, mapping_threshold=None):
    questions = validate_questions(questions)
    engine = engine or SimilarityEngine()
    # Resolve any encoding fallback before applying method-specific thresholds.
    engine.matrix([q["text"] for q in questions[:1]])
    if engine.requested_method != engine.method:
        duplicate_threshold = mapping_threshold = None
    duplicate_threshold = SIMILARITY_THRESHOLDS[engine.method] if duplicate_threshold is None else duplicate_threshold
    mapping_threshold = MAPPING_THRESHOLDS[engine.method] if mapping_threshold is None else mapping_threshold
    initial_method = engine.method
    classifications, warnings = classify_questions(questions, use_ml)
    pairs = engine.find_duplicates(questions, duplicate_threshold)
    mappings = map_questions(questions, units, engine, mapping_threshold)
    if initial_method != engine.method:
        duplicate_threshold = SIMILARITY_THRESHOLDS[engine.method]
        mapping_threshold = MAPPING_THRESHOLDS[engine.method]
        pairs = engine.find_duplicates(questions, duplicate_threshold)
        mappings = map_questions(questions, units, engine, mapping_threshold)
    if engine.warning:
        warnings.append(engine.warning)
    analysis = {"schema_version": 1, "id": str(uuid4()), "created_at": utc_now(), "updated_at": utc_now(),
                "document_name": document_name, "syllabus_name": syllabus_name, "questions": questions,
                "units": units, "classifications": classifications, "pairs": pairs, "mappings": mappings,
                "settings": {"requested_method": engine.requested_method, "method": engine.method,
                             "duplicate_threshold": duplicate_threshold, "mapping_threshold": mapping_threshold,
                             "use_ml": use_ml}, "warnings": warnings}
    return refresh_summary(analysis)


def refresh_summary(analysis):
    analysis["summary"] = analyze_quality(analysis["questions"], analysis["units"],
                                           analysis["classifications"], analysis["pairs"], analysis["mappings"],
                                           analysis.get("quality_weights"))
    analysis["updated_at"] = utc_now()
    return analysis
