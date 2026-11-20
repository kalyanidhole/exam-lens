"""Teacher corrections preserve the original machine output for auditability."""
from copy import deepcopy
from config import BLOOM_LEVELS, UNASSIGNED
from core.pipeline import refresh_summary


def correct_bloom(analysis, corrections: dict):
    result = deepcopy(analysis)
    ids = {q["id"] for q in result["questions"]}
    if not set(corrections).issubset(ids) or any(v not in BLOOM_LEVELS for v in corrections.values()):
        raise ValueError("Unknown question or Bloom level in corrections.")
    for item in result["classifications"]:
        if item["question_id"] in corrections:
            item["level"] = corrections[item["question_id"]]
            item["corrected"] = item["level"] != item["predicted_level"]
    return refresh_summary(result)


def correct_mappings(analysis, corrections: dict):
    result = deepcopy(analysis)
    units = {u["id"]: u["title"] for u in result["units"]}
    ids = {q["id"] for q in result["questions"]}
    if not set(corrections).issubset(ids) or any(v is not None and v not in units for v in corrections.values()):
        raise ValueError("Unknown question or unit in corrections.")
    for item in result["mappings"]:
        if item["question_id"] in corrections:
            item["unit_id"] = corrections[item["question_id"]]
            item["unit_title"] = units.get(item["unit_id"], UNASSIGNED)
            item["corrected"] = item["unit_id"] != item["predicted_unit_id"]
    return refresh_summary(result)


def review_pairs(analysis, statuses: dict):
    result = deepcopy(analysis)
    valid = {(p["question_a"], p["question_b"]) for p in result["pairs"]}
    if not set(statuses).issubset(valid) or any(v not in {"Pending review", "Confirmed", "Dismissed"} for v in statuses.values()):
        raise ValueError("Unknown pair or invalid review status.")
    for pair in result["pairs"]:
        pair["status"] = statuses.get((pair["question_a"], pair["question_b"]), pair["status"])
    return refresh_summary(result)
