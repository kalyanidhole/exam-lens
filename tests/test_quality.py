import pytest
from config import QUALITY_WEIGHTS
from core.quality_analyzer import analyze_quality
from core.review import correct_bloom, correct_mappings, review_pairs


def test_coherent_sample(analysis):
    s = analysis["summary"]
    assert s["total_questions"] == 34
    assert s["potential_duplicate_pairs"] >= 1
    assert s["unassigned_questions"] >= 3
    assert s["covered_units"] == 5
    assert s["unit_distribution"][1]["questions"] > s["total_questions"] / 2
    assert s["missing_marks"] == 1
    assert sum(s["bloom_distribution"].values()) == 34
    assert s["mapped_questions"] + s["unassigned_questions"] == 34
    assert 0 <= s["quality_score"] <= 100
    assert s["quality_score"] == round(sum(s["quality_components"][k] * w for k, w in s["quality_weights"].items()), 1)


def test_teacher_corrections_recompute_summary(analysis):
    qid = analysis["questions"][0]["id"]
    corrected = correct_bloom(analysis, {qid: "Create"})
    assert corrected["classifications"][0]["predicted_level"] == "Remember"
    assert corrected["summary"]["bloom_distribution"]["Create"] == analysis["summary"]["bloom_distribution"]["Create"] + 1
    remapped = correct_mappings(corrected, {qid: "U05"})
    assert remapped["summary"]["covered_units"] == 5
    assert remapped["mappings"][0]["corrected"]
    assert analysis["mappings"][0]["unit_id"] == "U01"
    unassigned = correct_mappings(corrected, {qid: None})
    assert unassigned["summary"]["unassigned_questions"] == analysis["summary"]["unassigned_questions"] + 1


def test_missing_unit_checklist(analysis):
    analysis["units"].append({"id": "U06", "title": "Operating Systems", "topics": ["Scheduling"]})
    s = analyze_quality(analysis["questions"], analysis["units"], analysis["classifications"], analysis["pairs"], analysis["mappings"])
    assert s["uncovered_units"] == 1
    assert any("Operating Systems" in line for line in s["observations"])


def test_pair_dismissal(analysis):
    statuses = {(p["question_a"], p["question_b"]): "Dismissed" for p in analysis["pairs"]}
    revised = review_pairs(analysis, statuses)
    assert revised["summary"]["potential_duplicate_pairs"] == 0
    assert revised["summary"]["quality_score"] > analysis["summary"]["quality_score"]


def test_invalid_corrections_and_weights(analysis):
    with pytest.raises(ValueError):
        correct_bloom(analysis, {"Q001": "Hard"})
    with pytest.raises(ValueError):
        correct_mappings(analysis, {"Q001": "U99"})
    with pytest.raises(ValueError):
        review_pairs(analysis, {("Q001", "Q001"): "Confirmed"})
    with pytest.raises(ValueError):
        analyze_quality(analysis["questions"], analysis["units"], analysis["classifications"], analysis["pairs"], analysis["mappings"], {**QUALITY_WEIGHTS, "marks": 9})
