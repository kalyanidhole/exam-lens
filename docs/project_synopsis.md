# Project synopsis

## Title

**ExamLens — AI-Powered Question Paper Quality and Syllabus Coverage Analyzer**

MCA Computer Science minor-project prototype intended for an academic demonstration at Amity University. The institution has not endorsed or validated the software or the sample content.

## Abstract

ExamLens assists teachers in reviewing question papers against a supplied syllabus. It extracts text from PDF, DOCX and TXT documents, identifies numbered questions and subquestions, and presents editable questions before analysis. An explainable verb baseline estimates Bloom cognitive levels; an optional supervised TF-IDF/Logistic Regression classifier illustrates learned classification. Lexical and optional pretrained semantic similarity identify candidate repetitions and suggest syllabus-unit mappings. Teachers can correct classifications, assignments and duplicate decisions. A Streamlit dashboard exposes raw measurements and a disclosed prototype quality heuristic, while SQLite preserves sessions and ReportLab, CSV and JSON exports support review and submission. The application processes document text locally and needs no paid APIs.

## Existing problem

Manual paper review requires checking coverage, repetition, marks and cognitive demand across many questions. Findings are often scattered across documents and are difficult to compare or reproduce. Keyword-only checks can miss paraphrases, while opaque AI judgments may overstate their certainty. Automated support should retain human oversight and explain its limitations.

## Proposed solution

Provide a local evidence dashboard with a reliable offline baseline and optional semantic embeddings. Preserve extracted originals alongside edits, display the matching/classification method, leave weak matches unassigned, allow teacher correction, and export the same corrected result that is saved in history.

## Objectives

1. Extract common document formats and support question/marks correction.
2. Estimate six Bloom levels with interpretable rules and an illustrative supervised model.
3. Identify exact and potentially similar question pairs without self-comparison.
4. Suggest question-to-unit/topic matches while retaining uncertainty.
5. Expose counts, marks, cognitive distributions and coverage beside a transparent heuristic.
6. Persist and reopen analyses locally and provide PDF/CSV/JSON reports.
7. Verify parsing, analysis, review, storage, exports and UI flows through repeatable tests.

## Scope

The MVP targets English Computer Science papers of approximately 20–100 questions, bounded at 200. It runs on a CPU laptop with Python 3.11+. It includes one local teacher workspace and no authentication or cloud database. OCR, handwritten content, advanced equation parsing, production deployment and official assessment certification are outside scope. Synthetic samples demonstrate the application; they are not real examination papers.

## Methodology

1. Validate upload format, byte size and bounded extracted text.
2. Extract PDF/DOCX/TXT text and recognize line-based question boundaries and marks.
3. Let the teacher correct question text and syllabus unit descriptions.
4. Classify cognitive demand using configurable verb cues or a locally trained linear classifier.
5. Compute TF-IDF or MiniLM cosine similarity for unique pairs and syllabus topics.
6. Retain a minimum-score threshold and an unassigned category.
7. Calculate raw quality metrics and an explainable weighted prototype heuristic.
8. Apply teacher corrections without overwriting the original machine prediction.
9. Persist atomic SQLite records and generate reports from the current result.
10. Evaluate using offline tests, real sample execution, measured ML holdout metrics and report rendering.

## Technologies

Python; Streamlit; Scikit-learn; optional Sentence Transformers/all-MiniLM-L6-v2; Pandas; NumPy; PyMuPDF; python-docx; SQLite; Plotly; ReportLab; Pytest; Joblib. Optional embeddings require PyTorch on CPU. The lightweight stack is sufficient for the complete user workflow.

## System modules

| Module | Responsibility |
|---|---|
| Document ingestion | Validation and memory-only text extraction |
| Question processing | Numbering, multiline/subquestion parsing, marks and preview editing |
| Bloom analysis | Rule rationale, supervised prediction and teacher correction |
| Similarity engine | Lexical/semantic cosine scoring, exact matches, bounded caching and fallback |
| Syllabus intelligence | Unit/topic extraction, best-match assignment and unassigned review |
| Quality analysis | Raw distributions, checklist, disclosed score components |
| Dashboard | Six navigable sections, real KPIs, interactive charts and editable tables |
| Persistence | Session metadata and normalized related tables with transactional updates |
| Reporting | Paginated PDF, question-level CSV and complete JSON |

## Expected outcomes and implemented deliverables

A working local application, a 34-question synthetic paper, a five-unit syllabus, a 90-example illustrative Bloom dataset, a reproducible training script, tests, generated reports and technical documentation. The benefit is more organized review evidence; accuracy improvement or time savings have not been established in a controlled study.

## Testing strategy

Use generated PDF/DOCX fixtures and bundled TXT for extraction; targeted cases for numbering and multiline marks; known action verbs for rules; a genuine stratified holdout for the demonstration classifier; deterministic lexical pairs; unassigned/missing-unit cases; correction propagation; SQLite restart/rollback checks; CSV/JSON/PDF checks; Streamlit interaction tests; and an optional no-download real-model test. Record measured results in `docs/testing.md` and `docs/evaluation.md`.

## Two-day implementation scope

Day 1 prioritizes the working offline pipeline, editable UI, metrics, storage and essential tests. Day 2 adds semantic integration, supervised training, report generation, review controls, visual polish and documentation. Optional semantic availability must not break the baseline. This schedule is a scope constraint, not a claim about time saved or a measured implementation duration.

## Future scope

Expert-labeled datasets, independent cross-institution evaluation, calibrated thresholds/probabilities, learning-outcome and blueprint support, OCR, richer subquestion hierarchy, accessibility evaluation and a complete append-only teacher-review audit trail.
