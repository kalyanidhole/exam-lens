import pytest
from core.question_extractor import extract_questions, validate_questions


def test_numbering_multiline_marks():
    text = "Paper heading\nQ1. Explain machine learning. [2 marks]\nQ.2 Define AI. (3 marks)\n3. Describe supervised learning.\nwith an example. [5]\nQuestion 4: What is classification?\n5(a) Explain decision trees.\n(b) Evaluate random forests."
    questions = extract_questions(text)
    assert len(questions) == 6
    assert [q["number"] for q in questions] == ["1", "2", "3", "4", "5(a)", "5(b)"]
    assert questions[2]["text"] == "Describe supervised learning. with an example."
    assert [q["marks"] for q in questions[:3]] == [2, 3, 5]
    assert questions[0]["original_text"] == "Q1. Explain machine learning. [2 marks]"
    assert questions[0]["text"] == "Explain machine learning."


def test_sentences_are_not_questions():
    questions = extract_questions("Explain AI. Give an example.\nContinue the discussion.\n\nCompare two agents. Give reasons.")
    assert len(questions) == 2
    assert "Give an example" in questions[0]["text"]


def test_sample_count(sample_questions):
    assert len(sample_questions) == 34
    assert len({q["id"] for q in sample_questions}) == 34
    assert sample_questions[12]["marks"] == 4


@pytest.mark.parametrize("text", ["", "   "])
def test_empty(text):
    with pytest.raises(ValueError):
        extract_questions(text)


@pytest.mark.parametrize("marks", [-1, 0, float("nan"), float("inf"), 1001])
def test_invalid_marks(sample_questions, marks):
    sample_questions[0]["marks"] = marks
    with pytest.raises(ValueError):
        validate_questions(sample_questions)


def test_updated_normalization(sample_questions):
    sample_questions[0]["text"] = "  Define SQL!  "
    revised = validate_questions(sample_questions)
    assert revised[0]["normalized_text"] == "define sql"
    assert "artificial intelligence" in revised[0]["original_text"]
