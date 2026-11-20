"""Line-based question parsing with numbered and lettered subquestions."""
import math
import re
from config import MAX_QUESTIONS, MAX_QUESTION_CHARS, MAX_TEXT_CHARS
from utils.helpers import normalize_text, comparison_text

# Order matters: 5(a) must be recognized before a simple numbered question.
START = re.compile(r"^\s*(?P<prefix>(?:question|q)\s*\.?\s*)?(?P<num>\d{1,3})"
                   r"(?:(?P<sub>\([a-zA-Z]\))\s*[.:)]?\s*|[.:)]\s+|"
                   r"(?(prefix)\s+|(?!)))(?P<body>[^\n]+)", re.I)
SUB = re.compile(r"^\s*\((?P<sub>[a-zA-Z])\)\s*(?P<body>.+)$")
MARKS = re.compile(r"(?:\[\s*(\d+(?:\.\d+)?)\s*(?:marks?)?\s*\]|"
                   r"\(\s*(\d+(?:\.\d+)?)\s*marks?\s*\)|"
                   r"[-–]\s*(\d+(?:\.\d+)?)\s*marks?)\s*$", re.I)
HEADING = re.compile(r"^(?:section\s+[a-z0-9]|part\s+[a-z0-9]|instructions?\s*:|"
                     r"(?:maximum|total)\s+marks\s*:|time\s*:|page\s+\d+)", re.I)


def extract_questions(text: str) -> list[dict]:
    if not text.strip():
        raise ValueError("The question paper contains no text.")
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError("Question paper text exceeds the character limit.")
    blocks, current, number, parent = [], [], None, None

    def flush():
        if current:
            blocks.append((number, "\n".join(current)))

    for line in normalize_text(text).splitlines():
        if not line.strip() or HEADING.match(line):
            continue
        match = START.match(line)
        sub = SUB.match(line)
        if match:
            flush()
            parent = match["num"]
            number = parent + (match["sub"] or "")
            current = [line]
        elif sub and parent:
            flush()
            number = parent + "(" + sub["sub"] + ")"
            current = [line]
        elif current:
            current.append(line)
    flush()
    if not blocks:
        # Explicit paragraphs, never individual sentences, are the fallback boundaries.
        blocks = [(None, p.strip()) for p in re.split(r"\n\s*\n", normalize_text(text))
                  if p.strip() and not HEADING.match(p.strip())]
    if len(blocks) > MAX_QUESTIONS:
        raise ValueError(f"At most {MAX_QUESTIONS} questions are supported per analysis.")
    questions = []
    for i, (number, original) in enumerate(blocks, 1):
        body = START.sub(lambda m: m["body"], original, count=1) if number else original
        if number and SUB.match(body):
            body = SUB.sub(lambda m: m["body"], body, count=1)
        mark = MARKS.search(body)
        marks = float(next(v for v in mark.groups() if v is not None)) if mark else None
        if mark:
            body = body[:mark.start()].strip()
        body = " ".join(body.split())
        if not body:
            continue
        questions.append({"id": f"Q{i:03d}", "number": number, "original_text": original,
                          "text": body, "normalized_text": comparison_text(body), "marks": marks})
    return validate_questions(questions)


def validate_questions(questions: list[dict]) -> list[dict]:
    if not questions or len(questions) > MAX_QUESTIONS:
        raise ValueError(f"Provide between 1 and {MAX_QUESTIONS} nonempty questions.")
    result, seen = [], set()
    for question in questions:
        q = dict(question)
        q["text"] = str(q.get("text", "")).strip()
        if not q["text"] or len(q["text"]) > MAX_QUESTION_CHARS:
            raise ValueError(f"Every question needs text of at most {MAX_QUESTION_CHARS} characters.")
        if q["id"] in seen:
            raise ValueError("Question IDs must be unique.")
        seen.add(q["id"])
        if q.get("marks") is not None:
            q["marks"] = float(q["marks"])
            if not math.isfinite(q["marks"]) or not 0 < q["marks"] <= 1000:
                raise ValueError("Marks must be positive numbers no greater than 1000.")
        q["normalized_text"] = comparison_text(q["text"])
        result.append(q)
    return result
