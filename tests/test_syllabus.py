import pytest
from core.syllabus_mapper import parse_syllabus, map_questions
from core.similarity_engine import SimilarityEngine
from core.question_extractor import extract_questions


def test_parse_units(sample_units):
    assert len(sample_units) == 5
    assert "Machine learning" in sample_units[1]["topics"]
    assert parse_syllabus("Unit I: Artificial Intelligence\nTopics: agents; search\nUnit II - Networks\n- protocols")[1]["title"] == "Networks"


def test_mapping_and_unassigned(sample_units):
    questions = extract_questions("1. Explain supervised learning and regression.\n2. Describe butterfly wings.")
    result = map_questions(questions, sample_units, SimilarityEngine())
    assert result[0]["unit_id"] == "U02"
    assert result[1]["unit_id"] is None
    assert result[1]["score"] == 0


def test_singular_plural_matching(sample_units):
    questions = extract_questions("1. Design an expert system for diagnosing faults in a computer.")
    result = map_questions(questions, sample_units, SimilarityEngine())
    assert result[0]["unit_id"] == "U01"


def test_no_units_and_bad_threshold(sample_questions, sample_units):
    with pytest.raises(ValueError, match="No syllabus"):
        parse_syllabus("No unit headings here")
    with pytest.raises(ValueError):
        map_questions(sample_questions, [], SimilarityEngine())
    with pytest.raises(ValueError):
        map_questions(sample_questions, sample_units, SimilarityEngine(), 2)


def test_topic_limits():
    with pytest.raises(ValueError, match="topics per"):
        parse_syllabus("Unit 1: Many topics\nTopics: " + ", ".join(f"topic {i}" for i in range(51)))
