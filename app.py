"""ExamLens: local, teacher-reviewed question paper analytics."""
from copy import deepcopy
import logging
from pathlib import Path
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from config import ROOT, BLOOM_LEVELS, UNASSIGNED, SIMILARITY_THRESHOLDS, MAPPING_THRESHOLDS
from core.document_parser import extract_text, DocumentError
from core.question_extractor import extract_questions, validate_questions
from core.syllabus_mapper import parse_syllabus
from core.similarity_engine import SimilarityEngine
from core.pipeline import run_analysis, refresh_summary
from core.review import correct_bloom, correct_mappings, review_pairs
from core.report_generator import csv_report, json_report, pdf_report, question_rows
from database.db import init_db, save_analysis, list_analyses, load_analysis

st.set_page_config(page_title="ExamLens | Assessment intelligence", page_icon="🔎", layout="wide", initial_sidebar_state="expanded")
logger = logging.getLogger(__name__)

st.markdown("""<style>
  .block-container {padding-top:2.2rem; padding-bottom:3rem; max-width:1500px;}
  h1,h2,h3 {letter-spacing:-.025em;}
  h1 {font-size:2.6rem !important;}
  [data-testid="stSidebar"] {background:#101F38;}
  [data-testid="stSidebar"] * {color:#F1F5FB;}
  [data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {color:#B6C5DD;}
  [data-testid="stSidebar"] [data-baseweb="radio"] {padding:.48rem 0;}
  [data-testid="stSidebar"] hr {border-color:#30445F;}
  [data-testid="stMetric"] {background:white; border:1px solid #DFE7F3; border-radius:14px; padding:1.2rem;}
  [data-testid="stMetricLabel"] {font-size:.9rem; color:#52647D;}
  [data-testid="stMetricValue"] {color:#14243D; font-weight:650;}
  .eyebrow {color:#2563EB; font-weight:700; letter-spacing:.13em; font-size:.78rem; margin-bottom:.5rem;}
  .intro {font-size:1.04rem; color:#52647D; max-width:800px; margin-bottom:1.5rem;}
  .local-badge {display:inline-block;background:#E8F5EF;color:#176644;padding:.35rem .7rem;border-radius:20px;font-size:.82rem;}
  [data-testid="stButton"] button {border-radius:9px; min-height:2.7rem;}
  [data-testid="stDownloadButton"] button {border-radius:9px;}
  @media(max-width:700px) {.block-container{padding:1rem;} h1{font-size:2rem !important;}}
</style>""", unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def get_engine(method: str, allow_download: bool = False):
    """Share one model/embedding cache across Streamlit reruns."""
    return SimilarityEngine(method, allow_download)


@st.cache_data(show_spinner=False, max_entries=8)
def generate_exports(analysis):
    return pdf_report(analysis), csv_report(analysis), json_report(analysis)


def show_error(exc):
    if isinstance(exc, (ValueError, DocumentError)):
        st.error(str(exc))
    elif isinstance(exc, (OSError, sqlite3.Error)):
        st.error("The local file or database could not be accessed. Check disk space and folder permissions, then retry.")
        logger.exception("Local storage error")
    else:
        st.error("This operation could not be completed. Check the input and retry. Technical details are available in the local terminal.")
        logger.exception("ExamLens operation failed")


def store(analysis):
    """Only replace the displayed result after persistence succeeds."""
    save_analysis(analysis)
    st.session_state.analysis = analysis


def load_demo():
    paper = ROOT / "data/sample_question_paper.txt"
    syllabus = ROOT / "data/sample_syllabus.txt"
    with st.spinner("Analyzing the bundled sample locally..."):
        analysis = run_analysis(extract_questions(paper.read_text()), parse_syllabus(syllabus.read_text()), paper.name, syllabus.name)
        store(analysis)
    st.success("Sample analysis saved. Explore the review pages or download a report.")


def header(kicker, title, description):
    st.markdown(f'<div class="eyebrow">{kicker}</div>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(f'<div class="intro">{description}</div>', unsafe_allow_html=True)


def bloom_chart(analysis):
    frame = pd.DataFrame(list(analysis["summary"]["bloom_distribution"].items()), columns=["Cognitive level", "Questions"])
    fig = px.bar(frame, x="Cognitive level", y="Questions", color="Cognitive level",
                 color_discrete_sequence=["#2563EB", "#4F83F1", "#12A59A", "#6875D9", "#9775CF", "#DA8F38"], text_auto=True)
    fig.update_layout(showlegend=False, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=0, r=10, t=10, b=0), height=320, font=dict(color="#243B5A"))
    fig.update_yaxes(dtick=1)
    st.plotly_chart(fig, width="stretch")


def coverage_chart(analysis, marks=False):
    frame = pd.DataFrame(analysis["summary"]["unit_distribution"])
    value = "marks" if marks else "questions"
    fig = px.bar(frame, y="title", x=value, orientation="h", text_auto=True,
                 color_discrete_sequence=["#2563EB"], labels={"title": "Syllabus unit", value: "Known marks" if marks else "Questions"})
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=0, r=20, t=10, b=0), height=320)
    fig.update_xaxes(dtick=1 if not marks else None)
    st.plotly_chart(fig, width="stretch")


def dashboard(analysis):
    header("ASSESSMENT INTELLIGENCE", "A clearer view of your question paper.",
           "Inspect cognitive demand, spot repeated questions, and see how your assessment connects to the syllabus.")
    if not analysis:
        with st.container(border=True):
            st.subheader("Start with a paper. Finish with evidence.")
            st.write("Upload your question paper and syllabus in Upload & Analyze, or explore a complete sample analysis.")
            st.caption("The authored sample includes 34 questions, five units, deliberate repetition, uneven coverage and out-of-syllabus questions.")
            if st.button("Explore sample analysis", type="primary", key="dashboard_demo"):
                load_demo()
                st.rerun()
        c1, c2, c3 = st.columns(3)
        for col, title, text in [(c1, "01 / Prepare", "Extract PDF, DOCX or TXT and correct the question preview."),
                                 (c2, "02 / Review", "Inspect NLP findings and apply your teaching judgment."),
                                 (c3, "03 / Share", "Keep a local history and export PDF, CSV and JSON reports.")]:
            with col, st.container(border=True):
                st.subheader(title)
                st.write(text)
        return
    summary = analysis["summary"]
    st.caption(f"Current paper: {analysis['document_name']} · Saved locally · {analysis['settings']['method'].upper()} matching")
    cols = st.columns(4)
    cols[0].metric("Total questions", summary["total_questions"])
    cols[1].metric("Mapped questions", f"{summary['mapped_questions']} / {summary['total_questions']}")
    cols[2].metric("Potential duplicate pairs", summary["potential_duplicate_pairs"])
    cols[3].metric("Covered units", f"{summary['covered_units']} / {summary['total_units']}")
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.subheader("Cognitive demand")
        st.caption("Bloom estimates describe cognitive demand. They do not measure student difficulty.")
        bloom_chart(analysis)
    with right, st.container(border=True):
        st.subheader("Syllabus coverage")
        st.caption("Mapped question count by unit; conceptual coverage needs teacher review.")
        coverage_chart(analysis)
    left, right = st.columns([1, 2])
    with left, st.container(border=True):
        st.metric("Prototype quality heuristic", f"{summary['quality_score']} / 100")
        st.caption(summary["score_label"])
        st.write(f"Known marks: {summary['total_marks'] if summary['total_marks'] is not None else 'Not available'}")
        st.write(f"Missing marks: {summary['missing_marks']} questions")
    with right, st.container(border=True):
        st.subheader("Review checklist")
        for item in summary["observations"]:
            st.write("• " + item)
    with st.expander("How the heuristic is calculated"):
        st.write("Score = sum(weight × component). Each component is between 0 and 1. This prototype does not validate exam quality or compliance with an assessment blueprint.")
        st.dataframe(pd.DataFrame([{"Component": k, "Weight": v, "Value": summary["quality_components"][k],
                                     "Contribution": round(v * summary["quality_components"][k], 2)} for k, v in summary["quality_weights"].items()]), hide_index=True, width="stretch")
        st.caption("Coverage = covered units / units; mapping = mapped questions / questions; uniqueness = 1 − questions in active duplicate pairs / questions; unit balance = 1 − largest unit count / questions; cognitive balance = 1 − largest Bloom count / questions; marks = questions with known marks / questions. Dismissed pairs do not reduce uniqueness.")


def upload_page():
    header("PREPARE & ANALYZE", "Bring your paper into focus.", "Upload both documents, review the extracted content, then run a local analysis.")
    left, right = st.columns(2)
    with left:
        paper = st.file_uploader("Question paper", type=["pdf", "docx", "txt"], key="paper_upload")
    with right:
        syllabus = st.file_uploader("Corresponding syllabus", type=["pdf", "docx", "txt"], key="syllabus_upload")
    st.caption("Maximum 10 MB per file, 100 PDF pages and 200 questions. Scanned PDFs need external OCR. TXT should use UTF-8.")
    c1, c2 = st.columns(2)
    extract_clicked = c1.button("Extract uploaded documents", type="primary", disabled=paper is None or syllabus is None)
    sample_clicked = c2.button("Prepare sample documents")
    if extract_clicked or sample_clicked:
        try:
            if sample_clicked:
                paper_name, syllabus_name = "sample_question_paper.txt", "sample_syllabus.txt"
                paper_text = (ROOT / "data" / paper_name).read_text()
                syllabus_text = (ROOT / "data" / syllabus_name).read_text()
            else:
                paper_name, syllabus_name = Path(paper.name).name, Path(syllabus.name).name
                paper_text = extract_text(paper.getvalue(), paper_name)
                syllabus_text = extract_text(syllabus.getvalue(), syllabus_name)
            questions = extract_questions(paper_text)
            st.session_state.draft = {"questions": questions, "paper_text": paper_text, "syllabus_text": syllabus_text,
                                      "paper_name": paper_name, "syllabus_name": syllabus_name}
            st.session_state.draft_revision = st.session_state.get("draft_revision", 0) + 1
        except Exception as exc:
            show_error(exc)
    draft = st.session_state.get("draft")
    if not draft:
        return
    revision = st.session_state.draft_revision
    st.divider()
    st.subheader("Review extracted questions")
    st.caption(f"Editing draft: {draft['paper_name']} · {len(draft['questions'])} extracted questions. Add, edit or delete rows. IDs and original text are preserved; new rows receive IDs on analysis. Marks are optional.")
    frame = pd.DataFrame(draft["questions"])[["id", "number", "text", "marks", "original_text"]]
    edited = st.data_editor(frame, num_rows="dynamic", key=f"questions_{revision}", hide_index=True, width="stretch",
                            disabled=["id", "original_text"],
                            column_config={"id": st.column_config.TextColumn("ID", width="small"),
                                           "number": "Paper number", "text": st.column_config.TextColumn("Question text", width="large", required=True),
                                           "marks": st.column_config.NumberColumn("Marks", min_value=0.5, max_value=1000, step=0.5),
                                           "original_text": st.column_config.TextColumn("Original extraction", width="medium")})
    with st.expander("Original question paper text"):
        st.text(draft["paper_text"])
    st.subheader("Review syllabus units and topics")
    syllabus_text = st.text_area("Editable syllabus", draft["syllabus_text"], height=240, key=f"syllabus_text_{revision}")
    if st.button("Preview parsed units"):
        try:
            units = parse_syllabus(syllabus_text)
            st.dataframe(pd.DataFrame([{"Unit": u["title"], "Topics": ", ".join(u["topics"])} for u in units]), hide_index=True, width="stretch")
        except Exception as exc:
            show_error(exc)
    st.subheader("Analysis settings")
    method_label = st.radio("Question and syllabus matching", ["TF-IDF · offline baseline", "Semantic · MiniLM embeddings"], horizontal=True)
    method = "tfidf" if method_label.startswith("TF-IDF") else "semantic"
    allow_download = False
    if method == "semantic":
        allow_download = st.checkbox("Allow the first model download from Hugging Face (requires internet)", value=False)
        st.caption("Only model files are downloaded. Your document text stays local. If unavailable, TF-IDF is used with its own default thresholds.")
    c1, c2 = st.columns(2)
    duplicate_threshold = c1.slider("Potential duplicate threshold", 0.1, 1.0, SIMILARITY_THRESHOLDS[method], 0.01, key=f"dup_{method}")
    mapping_threshold = c2.slider("Minimum syllabus match", 0.01, 0.95, MAPPING_THRESHOLDS[method], 0.01, key=f"map_{method}")
    use_ml = st.checkbox("Use the trained local Bloom classifier when available", value=False)
    st.caption("Thresholds are starting values. Cosine scores are not confidence probabilities. No ML artifact means the verb baseline remains active.")
    if st.button("Analyze & save locally", type="primary", width="stretch"):
        try:
            questions, used = [], set(edited["id"].dropna().astype(str))
            for row in edited.to_dict("records"):
                if pd.isna(row.get("id")) or not str(row.get("id", "")).strip():
                    next_id = 1
                    while f"Q{next_id:03d}" in used:
                        next_id += 1
                    row["id"] = f"Q{next_id:03d}"
                    used.add(row["id"])
                    row["original_text"] = str(row.get("text", ""))
                row["marks"] = None if pd.isna(row.get("marks")) else row["marks"]
                row["number"] = None if pd.isna(row.get("number")) else str(row["number"])
                questions.append(row)
            questions = validate_questions(questions)
            units = parse_syllabus(syllabus_text)
            progress = st.status("Running local analysis...", expanded=True)
            with progress:
                st.write("Preparing matching engine and Bloom classification...")
                engine = get_engine(method, allow_download)
                fallback = engine.method != method
                analysis = run_analysis(questions, units, draft["paper_name"], draft["syllabus_name"], engine, use_ml,
                                        None if fallback else duplicate_threshold, None if fallback else mapping_threshold)
                st.write("Saving questions, predictions and metrics to SQLite...")
                store(analysis)
                progress.update(label="Analysis saved. Open Dashboard or a review page.", state="complete", expanded=False)
            for warning in analysis["warnings"]:
                st.warning(warning)
            st.success(f"Analyzed {len(questions)} questions. Results and reports are ready.")
        except Exception as exc:
            show_error(exc)


def bloom_page(analysis):
    header("COGNITIVE DEMAND", "Look beyond the action verb.", "Review preliminary Bloom estimates and correct them using the learning outcomes and question context.")
    bloom_chart(analysis)
    rows = question_rows(analysis)
    frame = pd.DataFrame([{"ID": r["question_id"], "Question": r["question"], "Bloom level": r["bloom_level"],
                           "Confidence indicator": r["bloom_confidence"], "Method": r["bloom_method"], "Rationale": r["bloom_rationale"]} for r in rows])
    with st.form(f"bloom_form_{analysis['id']}"):
        edited = st.data_editor(frame, hide_index=True, width="stretch", key=f"bloom_editor_{analysis['id']}_{analysis['updated_at']}",
                                disabled=["ID", "Question", "Confidence indicator", "Method", "Rationale"],
                                column_config={"Bloom level": st.column_config.SelectboxColumn(options=BLOOM_LEVELS, required=True),
                                               "Question": st.column_config.TextColumn(width="large")})
        if st.form_submit_button("Apply & save Bloom corrections", type="primary"):
            store(correct_bloom(analysis, dict(zip(edited["ID"], edited["Bloom level"]))))
            st.rerun()
    st.caption("Rule support is a qualitative cue. ML probabilities are uncalibrated. Original predictions remain in JSON and CSV for review.")


def duplicates_page(analysis):
    header("QUESTION SIMILARITY", "Review repetition in context.", "Similar wording can be intentional. Compare each candidate pair before confirming or dismissing it.")
    settings = analysis["settings"]
    pair_method = settings.get("duplicate_method", settings["method"])
    st.caption(f"Current pair matching method: {pair_method.upper()} · Pairs are unique; questions are never compared with themselves.")
    threshold = st.slider("Similarity threshold", 0.1, 1.0, float(settings["duplicate_threshold"]), 0.01, key=f"review_threshold_{analysis['id']}")
    if st.button("Recalculate candidate pairs"):
        engine = get_engine(pair_method)
        result = deepcopy(analysis)
        statuses = {(p["question_a"], p["question_b"]): p["status"] for p in result["pairs"]}
        engine.matrix([q["text"] for q in result["questions"][:1]])
        if engine.method != pair_method:
            threshold = SIMILARITY_THRESHOLDS[engine.method]
        pairs = engine.find_duplicates(result["questions"], threshold)
        for pair in pairs:
            pair["status"] = statuses.get((pair["question_a"], pair["question_b"]), "Pending review")
        result["pairs"] = pairs
        result["settings"]["duplicate_threshold"] = threshold
        result["settings"]["duplicate_method"] = engine.method
        if engine.warning and engine.warning not in result["warnings"]:
            result["warnings"].append(engine.warning)
        store(refresh_summary(result))
        st.rerun()
    if not analysis["pairs"]:
        st.info("No pairs meet this threshold. Lower it to review more candidates. No match does not establish semantic uniqueness.")
    else:
        by_id = {q["id"]: q["text"] for q in analysis["questions"]}
        frame = pd.DataFrame([{"A": p["question_a"], "Question A": by_id[p["question_a"]], "B": p["question_b"],
                               "Question B": by_id[p["question_b"]], "Similarity": round(100 * p["score"], 1),
                               "Kind": p["kind"], "Review": p["status"]} for p in analysis["pairs"]])
        with st.form(f"pairs_form_{analysis['id']}"):
            edited = st.data_editor(frame, hide_index=True, width="stretch", key=f"pairs_{analysis['id']}_{analysis['updated_at']}",
                                    disabled=["A", "B", "Question A", "Question B", "Similarity", "Kind"],
                                    column_config={"Review": st.column_config.SelectboxColumn(options=["Pending review", "Confirmed", "Dismissed"], required=True),
                                                   "Similarity": st.column_config.NumberColumn(format="%.1f%%")})
            if st.form_submit_button("Apply & save pair reviews", type="primary"):
                statuses = {(r["A"], r["B"]): r["Review"] for r in edited.to_dict("records")}
                store(review_pairs(analysis, statuses))
                st.rerun()
    st.subheader("Compare any two questions")
    ids = [q["id"] for q in analysis["questions"]]
    left, right = st.columns(2)
    a = left.selectbox("First question", ids)
    b = right.selectbox("Second question", ids, index=min(1, len(ids) - 1))
    by_id = {q["id"]: q["text"] for q in analysis["questions"]}
    left.write(by_id[a])
    right.write(by_id[b])
    if st.button("Compare selected questions", disabled=a == b):
        engine = get_engine(pair_method)
        score = engine.matrix([by_id[a]], [by_id[b]])[0, 0]
        st.metric(f"{engine.method.upper()} cosine similarity", f"{score:.1%}")
        st.caption("An isolated TF-IDF comparison fits a two-question vocabulary; its score can differ from the paper-wide comparison.")
        if engine.warning:
            st.warning(engine.warning)


def coverage_page(analysis):
    header("SYLLABUS INTELLIGENCE", "See what the paper reaches.", "Mapping is evidence for review. Low matches stay unassigned until a teacher makes a decision.")
    cols = st.columns(3)
    cols[0].metric("Mapped questions", f"{analysis['summary']['mapped_percentage']}%")
    cols[1].metric("Covered units", f"{analysis['summary']['covered_percentage']}%")
    cols[2].metric("Needs review", analysis["summary"]["unassigned_questions"])
    left, right = st.columns(2)
    with left:
        coverage_chart(analysis)
    with right:
        coverage_chart(analysis, marks=True)
        st.caption("Marks include known values only; a blank unit total means no marks were available.")
    labels = {u["id"]: u["id"] + " · " + u["title"] for u in analysis["units"]}
    options = [UNASSIGNED, *labels.values()]
    lookup = {v: k for k, v in labels.items()}
    by_id = {q["id"]: q["text"] for q in analysis["questions"]}
    frame = pd.DataFrame([{"ID": m["question_id"], "Question": by_id[m["question_id"]],
                           "Unit": labels.get(m["unit_id"], UNASSIGNED), "Original match score": round(m["score"] * 100, 1),
                           "Original topic": m["matched_topic"], "Teacher corrected": m["corrected"]} for m in analysis["mappings"]])
    with st.form(f"coverage_form_{analysis['id']}"):
        edited = st.data_editor(frame, hide_index=True, width="stretch", key=f"coverage_{analysis['id']}_{analysis['updated_at']}",
                                disabled=["ID", "Question", "Original match score", "Original topic", "Teacher corrected"],
                                column_config={"Unit": st.column_config.SelectboxColumn(options=options, required=True),
                                               "Question": st.column_config.TextColumn(width="large"),
                                               "Original match score": st.column_config.NumberColumn(format="%.1f%%")})
        if st.form_submit_button("Apply & save unit corrections", type="primary"):
            store(correct_mappings(analysis, {r["ID"]: lookup.get(r["Unit"]) for r in edited.to_dict("records")}))
            st.rerun()
    with st.expander("Extracted syllabus units and topics"):
        for unit in analysis["units"]:
            st.write(f"**{unit['id']} · {unit['title']}**")
            st.write(", ".join(unit["topics"]))


def reports_page(analysis):
    header("REPORTS & HISTORY", "Keep the evidence. Share the findings.", "Saved analyses survive restarts. Exports include the latest applied teacher corrections.")
    if analysis:
        st.subheader("Export current analysis")
        st.write(analysis["document_name"])
        pdf, csv, json = generate_exports(analysis)
        cols = st.columns(3)
        cols[0].download_button("Download PDF report", pdf, "examlens_report.pdf", "application/pdf", width="stretch")
        cols[1].download_button("Download question CSV", csv, "examlens_questions.csv", "text/csv", width="stretch")
        cols[2].download_button("Download complete JSON", json, "examlens_analysis.json", "application/json", width="stretch")
        st.caption("CSV contains question-level analysis; JSON contains all findings and prediction provenance. Only applied corrections are included.")
        with st.expander("Current analysis summary"):
            st.json(analysis["summary"])
        st.divider()
    st.subheader("Saved analyses")
    history = list_analyses()
    if not history:
        st.info("Your first analysis will appear here after it is saved.")
        return
    st.dataframe(pd.DataFrame([{"Paper": h["document_name"], "Created (UTC)": h["created_at"],
                                "Last saved (UTC)": h["updated_at"], "Questions": h["summary"]["total_questions"],
                                "Mapped (%)": h["summary"]["mapped_percentage"]} for h in history]), hide_index=True, width="stretch")
    ids = [h["id"] for h in history]
    labels = {h["id"]: f"{h['document_name']} · {h['created_at']} · {h['id'][:8]}" for h in history}
    selected = st.selectbox("Analysis to reopen", ids, format_func=lambda x: labels[x])
    if st.button("Open saved analysis", type="primary"):
        reopened = load_analysis(selected)
        if reopened:
            st.session_state.analysis = reopened
            st.rerun()
        else:
            st.error("The selected analysis was not found. Refresh the history and retry.")


def main():
    try:
        init_db()
    except (OSError, sqlite3.Error) as exc:
        show_error(exc)
        st.stop()
    with st.sidebar:
        st.markdown("## 🔎 ExamLens")
        st.caption("QUESTION PAPER INTELLIGENCE")
        st.divider()
        page = st.radio("Workspace", ["Dashboard", "Upload & Analyze", "Bloom Analysis", "Duplicate Detection", "Syllabus Coverage", "Reports & History"], label_visibility="collapsed", key="navigation")
        st.divider()
        st.caption("MCA COMPUTER SCIENCE\n\nAcademic prototype · Amity University")
        st.caption("Local processing. No paid APIs.\n\nAutomated findings need teacher review.")
    analysis = st.session_state.get("analysis")
    if analysis and analysis.get("warnings"):
        with st.expander("Analysis method notices"):
            for warning in analysis["warnings"]:
                st.warning(warning)
    try:
        if page == "Dashboard":
            dashboard(analysis)
        elif page == "Upload & Analyze":
            upload_page()
        elif page == "Reports & History":
            reports_page(analysis)
        elif not analysis:
            st.info("Load the sample from Dashboard or create an analysis in Upload & Analyze first.")
        elif page == "Bloom Analysis":
            bloom_page(analysis)
        elif page == "Duplicate Detection":
            duplicates_page(analysis)
        elif page == "Syllabus Coverage":
            coverage_page(analysis)
    except Exception as exc:
        show_error(exc)
    st.divider()
    st.caption("ExamLens · Evidence for better assessment decisions · Prototype heuristic, human judgment")


if __name__ == "__main__":
    main()
