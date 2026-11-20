"""Raw measurements plus a disclosed prototype heuristic, never a validated grade."""
from collections import Counter
from config import BLOOM_LEVELS, QUALITY_WEIGHTS


def analyze_quality(questions: list[dict], units: list[dict], classifications: list[dict],
                    pairs: list[dict], mappings: list[dict], weights: dict | None = None) -> dict:
    weights = QUALITY_WEIGHTS if weights is None else weights
    if set(weights) != set(QUALITY_WEIGHTS) or any(v < 0 for v in weights.values()) or sum(weights.values()) != 100:
        raise ValueError("Quality weights must use the six documented components and sum to 100.")
    n = len(questions)
    if not n or not units:
        raise ValueError("Quality analysis requires questions and syllabus units.")
    question_by_id = {q["id"]: q for q in questions}
    counts = Counter(m["unit_id"] for m in mappings if m["unit_id"])
    blooms = Counter(c["level"] for c in classifications)
    known = [q["marks"] for q in questions if q.get("marks") is not None]
    missing = n - len(known)
    active_pairs = [p for p in pairs if p.get("status") != "Dismissed"]
    duplicate_ids = {p[k] for p in active_pairs for k in ("question_a", "question_b")}
    covered = sum(bool(counts[u["id"]]) for u in units)
    mapped = sum(counts.values())
    unit_rows = []
    for unit in units:
        marks = [question_by_id[m["question_id"]].get("marks") for m in mappings if m["unit_id"] == unit["id"]]
        unit_rows.append({"unit_id": unit["id"], "title": unit["title"], "questions": counts[unit["id"]],
                          "marks": sum(v for v in marks if v is not None) if any(v is not None for v in marks) else None})
    components = {"coverage": covered / len(units), "mapping": mapped / n,
                  "uniqueness": 1 - len(duplicate_ids) / n,
                  "unit_balance": 1 - max(counts.values(), default=0) / n,
                  "cognitive_balance": 1 - max(blooms.values(), default=0) / n,
                  "marks": len(known) / n}
    observations, recommendations = [], []
    if active_pairs:
        observations.append(f"{len(active_pairs)} potential duplicate pair(s) need review or are teacher-confirmed.")
        recommendations.append("Review similar pairs in context; revise unnecessary repetition.")
    absent = [u["title"] for u in units if not counts[u["id"]]]
    if absent:
        observations.append("Units with no mapped questions: " + "; ".join(absent) + ".")
        recommendations.append("Check the intended exam scope before adding questions from missing units.")
    if max(counts.values(), default=0) / n > 0.5:
        observations.append("More than half of questions map to one syllabus unit.")
        recommendations.append("Review unit balance against your assessment blueprint.")
    if max(blooms.values(), default=0) / n > 0.5:
        observations.append("More than half of questions share one estimated cognitive level.")
        recommendations.append("Review cognitive demand across the learning outcomes.")
    if mapped < n:
        observations.append(f"{n - mapped} question(s) are unassigned and need teacher review.")
        recommendations.append("Review unassigned questions and their syllabus wording before judging them out of scope.")
    if missing:
        observations.append(f"Marks are missing for {missing} question(s); totals include known marks only.")
        recommendations.append("Complete marks and check the sum against the official paper total.")
    if len(set(known)) > 1:
        observations.append("Question marks vary. This may be intentional; verify the assessment scheme.")
    return {"total_questions": n, "total_marks": sum(known) if known else None,
            "missing_marks": missing, "mapped_questions": mapped, "unassigned_questions": n - mapped,
            "mapped_percentage": round(mapped / n * 100, 1), "covered_units": covered,
            "total_units": len(units), "uncovered_units": len(units) - covered,
            "covered_percentage": round(covered / len(units) * 100, 1),
            "potential_duplicate_pairs": len(active_pairs), "candidate_pairs": len(pairs),
            "confirmed_duplicate_pairs": sum(p.get("status") == "Confirmed" for p in pairs),
            "bloom_distribution": {level: blooms[level] for level in BLOOM_LEVELS},
            "unit_distribution": unit_rows,
            "quality_score": round(sum(weights[k] * v for k, v in components.items()), 1),
            "quality_components": components, "quality_weights": dict(weights),
            "observations": observations or ["No concern was triggered by the configured checklist."],
            "recommendations": recommendations or ["Teacher review remains necessary before use."],
            "score_label": "Prototype heuristic; not a validated academic quality measurement"}
