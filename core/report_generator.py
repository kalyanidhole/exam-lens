"""CSV/JSON and paginated ReportLab reports derived from the current analysis."""
import csv
from io import BytesIO, StringIO
import json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, LongTable, TableStyle, KeepTogether
from core.pipeline import refresh_summary
from utils.helpers import format_local_datetime


def question_rows(analysis: dict) -> list[dict]:
    classifications = {x["question_id"]: x for x in analysis["classifications"]}
    mappings = {x["question_id"]: x for x in analysis["mappings"]}
    rows = []
    for q in analysis["questions"]:
        bloom, mapping = classifications[q["id"]], mappings[q["id"]]
        rows.append({"question_id": q["id"], "number": q.get("number"), "question": q["text"],
                     "original_text": q["original_text"], "marks": q.get("marks"), "bloom_level": bloom["level"],
                     "bloom_predicted_level": bloom["predicted_level"], "bloom_corrected": bloom["corrected"],
                     "bloom_confidence": "Teacher assigned" if bloom["corrected"] else bloom["confidence"],
                     "bloom_method": "Teacher correction" if bloom["corrected"] else bloom["method"],
                     "bloom_rationale": bloom["rationale"], "syllabus_unit": mapping["unit_title"],
                     "unit_corrected": mapping["corrected"], "unit_predicted_id": mapping["predicted_unit_id"],
                     "original_match_score": mapping["score"], "matched_topic": mapping["matched_topic"]})
    return rows


def csv_report(analysis: dict) -> bytes:
    rows = question_rows(analysis)
    stream = StringIO(newline="")
    if not rows:
        return b""
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        # Prevent spreadsheet formula execution when opening untrusted question text.
        writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
                         for k, v in row.items()})
    return stream.getvalue().encode("utf-8-sig")


def json_report(analysis: dict) -> bytes:
    return json.dumps(analysis, ensure_ascii=False, indent=2, allow_nan=False).encode("utf-8")


def pdf_report(analysis: dict) -> bytes:
    from copy import deepcopy
    analysis = refresh_summary(deepcopy(analysis))
    summary = analysis["summary"]
    stream = BytesIO()
    regular = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
    bold = regular.with_name("DejaVuSans-Bold.ttf")
    font, bold_font = "Helvetica", "Helvetica-Bold"
    if regular.exists() and bold.exists():
        for name, path in (("ExamLens", regular), ("ExamLensBold", bold)):
            if name not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(name, str(path)))
        font, bold_font = "ExamLens", "ExamLensBold"
    styles = getSampleStyleSheet()
    for name in ("Normal", "BodyText", "Title", "Heading1", "Heading2", "Heading3"):
        styles[name].fontName = bold_font if name in {"Title", "Heading1", "Heading2", "Heading3"} else font
    styles["Heading2"].keepWithNext = True
    styles["Heading3"].keepWithNext = True
    styles["BodyText"].fontSize = 9
    styles["BodyText"].leading = 14
    styles["BodyText"].spaceAfter = 6
    styles["Title"].textColor = colors.HexColor("#14243D")
    styles["Heading2"].textColor = colors.HexColor("#1D4ED8")
    styles.add(ParagraphStyle(name="Cell", fontName=font, fontSize=8, leading=12, spaceAfter=0,
                             wordWrap="CJK"))
    styles.add(ParagraphStyle(name="CellHead", parent=styles["Cell"], fontName=bold_font, textColor=colors.white))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=12))
    doc = SimpleDocTemplate(stream, pagesize=A4, rightMargin=42, leftMargin=42, topMargin=54, bottomMargin=46,
                            title="ExamLens - Question Paper Analysis", author="ExamLens")
    width = A4[0] - 84
    story = []

    def para(value, style="BodyText"):
        text = str(value).replace("\x00", "")
        if font == "Helvetica":
            text = text.encode("latin-1", "replace").decode("latin-1")
        return Paragraph(escape(text).replace("\n", "<br/>"), styles[style])

    def heading(title):
        story.append(para(title, "Heading2"))

    def table(headers, rows, fractions):
        data = [[para(h, "CellHead") for h in headers]] + [[para("-" if v is None else v, "Cell") for v in row] for row in rows]
        t = LongTable(data, colWidths=[width * f for f in fractions], repeatRows=1, splitByRow=1, splitInRow=1, hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14243D")),
                               ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F0F5FC")]),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 7),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                               ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#2563EB"))]))
        story.extend([t, Spacer(1, 12)])

    story.extend([para("ExamLens", "Title"), para("Question Paper Quality & Syllabus Coverage Analysis", "Heading2"),
                  para("Academic demonstration | MCA Computer Science | Amity University", "Small"),
                  para(f"Question paper: {analysis['document_name']}"), para(f"Syllabus: {analysis['syllabus_name']}"),
                  para(f"Analysis date: {format_local_datetime(analysis['created_at'])} | Last updated: {format_local_datetime(analysis['updated_at'])}", "Small")])
    heading("Executive summary")
    story.append(para(f"Analyzed {summary['total_questions']} questions. {summary['mapped_percentage']}% are mapped to a syllabus unit; "
                      f"{summary['covered_units']} of {summary['total_units']} units have a mapped question. "
                      f"{summary['potential_duplicate_pairs']} potential duplicate pairs remain active. All automated findings require teacher review."))
    table(["Measurement", "Result"], [
        ["Total questions", summary["total_questions"]], ["Known extracted marks", summary["total_marks"]],
        ["Questions with missing marks", summary["missing_marks"]], ["Mapped questions", summary["mapped_questions"]],
        ["Unassigned questions", summary["unassigned_questions"]], ["Covered units", f"{summary['covered_units']} / {summary['total_units']}"],
        ["Teacher-confirmed duplicate pairs", summary["confirmed_duplicate_pairs"]],
        ["Prototype heuristic score", f"{summary['quality_score']} / 100 (not validated)"]], [.66, .34])
    heading("Bloom taxonomy: estimated cognitive demand")
    story.append(para("Bloom levels describe estimated cognitive demand, not student difficulty. Teacher corrections are included."))
    table(["Bloom level", "Questions"], list(summary["bloom_distribution"].items()), [.66, .34])
    heading("Syllabus coverage")
    table(["Unit", "Questions", "Known marks"], [[u["title"], u["questions"], u["marks"]] for u in summary["unit_distribution"]], [.60, .20, .20])
    heading("Potential duplicate questions")
    by_id = {q["id"]: q["text"] for q in analysis["questions"]}
    if analysis["pairs"]:
        table(["Pair and question text", "Similarity", "Review"], [
            [f"{p['question_a']}: {by_id[p['question_a']]}\n{p['question_b']}: {by_id[p['question_b']]}",
             f"{p['score']:.1%}\n{p['method']}\n{p['kind']}", p["status"]] for p in analysis["pairs"]], [.62, .20, .18])
    else:
        story.append(para("No question pair met the configured threshold. This does not establish that all questions are distinct."))
    heading("Unassigned questions")
    unassigned = [m for m in analysis["mappings"] if m["unit_id"] is None]
    if unassigned:
        table(["Question", "Original best match score"], [[m["question_id"] + ": " + by_id[m["question_id"]], f"{m['score']:.1%}"] for m in unassigned], [.78, .22])
    else:
        story.append(para("All questions are assigned. Semantic or lexical matching does not prove conceptual coverage."))
    heading("Quality observations and recommendations")
    for item in summary["observations"] + summary["recommendations"]:
        story.append(para("- " + item))
    heading("Methodology and limitations")
    settings = analysis["settings"]
    for text in [f"Similarity method: {settings['method']}; duplicate threshold: {settings['duplicate_threshold']:.2f}; mapping threshold: {settings['mapping_threshold']:.2f}.",
                 f"Candidate pair method: {settings.get('duplicate_method', settings['method'])}. Per-pair methods and human review states are retained in JSON.",
                 "Question-to-unit matching takes the maximum cosine score over each unit title, individual topics and combined unit description. Scores are similarities, not calibrated confidence probabilities.",
                 "Verb rules are preliminary. A trained Bloom model uses TF-IDF with Logistic Regression; its probabilities are uncalibrated. The bundled training corpus is authored demonstration data, not a validated academic dataset.",
                 "Heuristic score = sum(weight x component). Weights: " + ", ".join(f"{k}={v}" for k, v in summary["quality_weights"].items()) + ".",
                 "Components: coverage=covered units/units; mapping=mapped questions/questions; uniqueness=1-questions in active duplicate pairs/questions; unit balance=1-largest unit count/questions; cognitive balance=1-largest Bloom count/questions; marks=questions with known marks/questions. This heuristic is not an official quality grade. A higher score is not proof of a better assessment.",
                 "Missing marks make totals partial. Variable marks can be intentional. Thresholds and concentration alerts are configurable prototype choices, not university standards. Coverage counts do not measure learning-outcome attainment.",
                 "Local document processing; no external AI API. OCR and automatic assessment-blueprint validation are outside this prototype. PDF layout and complex paper numbering may need manual correction."] + analysis.get("warnings", []):
        story.append(para(text, "Small"))
    heading("Question analysis and teacher corrections")
    for row in question_rows(analysis):
        # Normal question blocks stay together; an over-page block can still flow.
        title = para(f"{row['question_id']} | {row['bloom_level']} | {row['syllabus_unit']}", "Heading3")
        story.append(KeepTogether([title,
            para(f"Marks: {row['marks'] if row['marks'] is not None else 'Not specified'} | {row['bloom_method']}", "Small"),
            para(row["question"]),
            para(f"Bloom: {row['bloom_confidence']}. Unit correction: {'Yes' if row['unit_corrected'] else 'No'}. Original match score: {row['original_match_score']:.1%}.", "Small")]))

    def page_footer(canvas, document):
        canvas.saveState()
        canvas.setFont(font, 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(42, 27, "ExamLens | Local academic prototype | Teacher review required")
        canvas.drawRightString(A4[0] - 42, 27, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=page_footer, onLaterPages=page_footer)
    return stream.getvalue()
