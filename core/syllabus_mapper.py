"""Unit/topic extraction and conservative best-topic matching."""
import re
from config import MAX_UNITS, MAX_TEXT_CHARS, MAPPING_THRESHOLDS, UNASSIGNED, MAX_TOPICS_PER_UNIT, MAX_SYLLABUS_TOPICS
from core.similarity_engine import SimilarityEngine
from utils.helpers import normalize_text

UNIT = re.compile(r"^\s*(?:unit|module)\s*[-–]?\s*(\d+|[IVXLCDM]+)\s*(?:[:.\-–]\s*|\s+)(.*)$", re.I)


def parse_syllabus(text: str) -> list[dict]:
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError("Syllabus exceeds the text limit.")
    units, current = [], None
    for line in normalize_text(text).splitlines():
        match = UNIT.match(line)
        if match:
            if current:
                units.append(current)
            current = {"id": f"U{len(units) + 1:02d}", "number": match[1],
                       "title": match[2].strip() or f"Unit {match[1]}", "topics": [], "text": line}
        elif current and line.strip():
            current["text"] += "\n" + line
            clean = re.sub(r"^(?:topics?\s*:|[-•*]\s*)", "", line, flags=re.I)
            current["topics"].extend(p.strip(" .-") for p in re.split(r"[,;\n]", clean) if p.strip(" .-"))
    if current:
        units.append(current)
    if not units:
        raise ValueError("No syllabus units found. Use headings such as 'Unit 1: Machine Learning' followed by 'Topics: ...'.")
    if len(units) > MAX_UNITS:
        raise ValueError(f"At most {MAX_UNITS} syllabus units are supported.")
    for unit in units:
        unit["topics"] = list(dict.fromkeys(unit["topics"]))
        if len(unit["topics"]) > MAX_TOPICS_PER_UNIT:
            raise ValueError(f"At most {MAX_TOPICS_PER_UNIT} topics per syllabus unit are supported.")
    if sum(len(unit["topics"]) for unit in units) > MAX_SYLLABUS_TOPICS:
        raise ValueError(f"At most {MAX_SYLLABUS_TOPICS} syllabus topics are supported overall.")
    return units


def map_questions(questions: list[dict], units: list[dict], engine: SimilarityEngine,
                  threshold: float | None = None) -> list[dict]:
    if not units:
        raise ValueError("At least one syllabus unit is required.")
    if threshold is not None and not 0 <= threshold <= 1:
        raise ValueError("Mapping threshold must be between 0 and 1.")
    candidates = [(unit, topic) for unit in units for topic in
                  [unit["title"], *unit["topics"], unit["title"] + ". " + ", ".join(unit["topics"])]]
    scores = engine.matrix([q["text"] for q in questions], [topic for _, topic in candidates])
    threshold = MAPPING_THRESHOLDS[engine.method] if threshold is None else threshold
    result = []
    for q, row in zip(questions, scores):
        index = int(row.argmax())
        unit, topic = candidates[index]
        score = float(row[index])
        assigned = score >= threshold and score > 0
        result.append({"question_id": q["id"], "unit_id": unit["id"] if assigned else None,
                       "predicted_unit_id": unit["id"] if assigned else None,
                       "unit_title": unit["title"] if assigned else UNASSIGNED,
                       "matched_topic": topic if assigned else None, "score": score,
                       "suggested_unit_id": unit["id"], "method": engine.method, "corrected": False})
    return result
