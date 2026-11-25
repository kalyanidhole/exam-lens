import csv
from io import StringIO
import json
import fitz
from core.report_generator import csv_report, json_report, pdf_report
from core.review import correct_bloom, correct_mappings


def test_exports_and_teacher_corrections(analysis):
    analysis["created_at"] = "2026-11-25T18:45:00+00:00"
    result = correct_mappings(correct_bloom(analysis, {"Q001": "Create"}), {"Q001": "U05"})
    rows = list(csv.DictReader(StringIO(csv_report(result).decode("utf-8-sig"))))
    assert len(rows) == 34
    assert rows[0]["bloom_level"] == "Create"
    assert rows[0]["bloom_predicted_level"] == "Remember"
    assert rows[0]["syllabus_unit"] == "Software Engineering"
    assert json.loads(json_report(result)) == result
    with fitz.open(stream=pdf_report(result), filetype="pdf") as pdf:
        text = "\n".join(page.get_text() for page in pdf)
        assert len(pdf) >= 3
        assert "ExamLens" in text
        assert "Q001 | Create | Software Engineering" in text
        assert "Unassigned questions" in text
        assert "not validated" in text
        assert "Analysis date: 26 11 2026, 12:15 AM" in text
        assert "(UTC)" not in text


def test_report_long_text_and_untrusted_markup(analysis):
    analysis["document_name"] = "<script> & Examination"
    analysis["questions"][0]["text"] = "Explain <xml> & a long concept. " * 160
    with fitz.open(stream=pdf_report(analysis), filetype="pdf") as pdf:
        assert len(pdf) > 3
        assert "<script> & Examination" in pdf[0].get_text()
    analysis["questions"][0]["text"] = "=HYPERLINK(\"bad\")"
    rows = list(csv.DictReader(StringIO(csv_report(analysis).decode("utf-8-sig"))))
    assert rows[0]["question"].startswith("'=")
