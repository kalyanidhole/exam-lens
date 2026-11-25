# ExamLens

ExamLens is a local MCA Computer Science prototype for analyzing question-paper
quality and syllabus coverage. Teachers can inspect extracted questions, review
automated estimates, correct findings, and export the corrected analysis.

The problem: reviewing repetition, cognitive demand, and coverage by hand is
time-consuming. The objective is to support that review with explainable evidence;
teacher judgment remains necessary.

## Quick start on this computer

An existing Python 3.11 virtual environment is present. Open a terminal and run:

```bash
cd /home/ubuntu/Desktop/Me/kalyani/kalyani-project/exam-lens
source .venv/bin/activate
python -m streamlit run app.py
```

Open **http://localhost:8501** in your browser. Keep the terminal open. Press
**Ctrl+C** in that terminal to stop the app. On later runs, repeat these three
commands; installation and model training are not required each time.

If port 8501 is already occupied, open the existing app or use:

```bash
python -m streamlit run app.py --server.port 8502
```

Then open http://localhost:8502. Run Streamlit as shown above, rather than using
`python app.py` or the editor's ordinary Run Python File button.

## Fresh Ubuntu installation

Requirements: Ubuntu, Python **3.11 or newer**, pip, and venv. Internet is needed
to install packages and optionally download MiniLM; baseline analysis runs offline.
Check `python3 --version` before continuing. On an Ubuntu installation whose
default Python is older than 3.11, install a supported Python first and use that
interpreter in the venv command.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
cd /path/to/exam-lens
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No API key, GPU, database server, login, or paid service is required. SQLite tables
are created automatically. Keep the project directory writable. The server binds
to `127.0.0.1` by default.

## Demonstration walkthrough

1. Open the app and click **Explore sample analysis** on Dashboard for an immediate
   offline demonstration.
2. Inspect the metrics, Bloom distribution, syllabus coverage, and review checklist.
3. Visit **Bloom Analysis**, **Duplicate Detection**, and **Syllabus Coverage**.
   Edit a finding, then click its **Apply & save** button to persist the correction.
4. Visit **Reports & History** to download PDF, CSV, or JSON and reopen a saved
   analysis. Saved sessions remain available after restarting the application.
5. For the full preparation workflow, open **Upload & Analyze**, click
   **Prepare sample documents**, review the question table and syllabus, then click
   **Analyze & save locally**. The default uses TF-IDF and verb-based Bloom rules.

For your own documents, upload both a paper and matching syllabus (PDF, DOCX, or
UTF-8 TXT), prepare the uploaded documents, edit extraction errors, and analyze.
Use clear syllabus headings such as `Unit 1: Machine Learning` followed by topics.
Scanned PDFs require external OCR before upload.

Sample files: `data/sample_question_paper.txt` (34 questions),
`data/sample_syllabus.txt` (five units), and `data/bloom_training_data.csv`
(90 authored examples). These are synthetic demonstration data, not real
university papers or independently validated labels.

The default sample produces 31 mapped questions, three unassigned questions,
five covered units, and one candidate duplicate pair in the verified environment.
Semantic matching finds an additional paraphrase pair. Package changes can affect
predictions; inspect actual results rather than assuming these values.

## Optional semantic matching

The app includes a functional TF-IDF fallback. For contextual similarity using
`sentence-transformers/all-MiniLM-L6-v2`, run once in the activated environment:

```bash
python -m pip install -r requirements-semantic.txt
python scripts/cache_model.py
```

The second command downloads public model files and requires internet. Uploaded
document text stays local. After caching, choose **Semantic · MiniLM embeddings**
under Upload & Analyze; the model can run on CPU offline. Alternatively, the UI
offers explicit first-download permission. An unavailable model produces a warning
and TF-IDF fallback, not fabricated semantic results.

Initial duplicate thresholds: TF-IDF 0.70, semantic 0.80. Initial unit-mapping
thresholds: TF-IDF 0.14, semantic 0.35. Adjust them for actual course material.
These are starting values, not validated cutoffs.

## Optional supervised Bloom classifier

```bash
python -m ml.train_model
```

This validates the training CSV, performs a stratified holdout evaluation, prints
accuracy, precision, recall, F1, and a confusion matrix, then refits on the full
dataset. It saves `ml/models/bloom.joblib` and `ml/models/bloom.metrics.json`.
Select **Use the trained local Bloom classifier when available** before analyzing.
Without a usable model, the explainable verb baseline remains available.

The measured sample holdout accuracy was 72.7% on only 22 authored examples;
this does not establish real-world academic accuracy. See
[evaluation](docs/evaluation.md) for methods, limitations, and the confusion matrix.
Only use model artifacts created locally by a trusted source.

## Verification commands

From the project root with the environment activated:

```bash
python -m compileall -q -x '/\.venv/' .
python -m pip check
python -m pytest -q
python scripts/demo.py
```

The demo saves a session to SQLite, asserts that its summary survives reload, and
writes `reports/sample_analysis.pdf`, `.csv`, and `.json`. Repeating it adds a
session and replaces those sample report files.

After installing and caching MiniLM, verify the actual semantic model offline:

```bash
HF_HUB_OFFLINE=1 RUN_SEMANTIC=1 python -m pytest -q -m semantic
HF_HUB_OFFLINE=1 python scripts/demo.py --method semantic --use-ml
```

Verification on 25 November 2026: source compilation and dependency checks passed;
default tests **57 passed, 1 skipped**; the separate real-MiniLM test **1 passed**.
The default skip is intentional until `RUN_SEMANTIC=1` is set. Streamlit started
successfully and its `/_stcore/health` endpoint returned `ok`. AppTest covers all
six sections, sample analysis, corrections, exports, and reopening saved history.
Training was rerun to a temporary artifact with the metrics reported above.
See [testing details](docs/testing.md) for coverage and earlier verification.

## Features and technology

- PDF/DOCX/TXT validation and extraction; numbered/multiline question parsing,
  marks extraction, and editable previews.
- Six Bloom levels using explainable verb rules or TF-IDF + Logistic Regression.
- Exact matches and TF-IDF/MiniLM cosine similarity; unique candidate pairs,
  adjustable thresholds, and teacher review.
- Unit/topic parsing, thresholded syllabus mapping, unassigned questions,
  question counts and known marks by unit.
- Actual analysis metrics, Plotly charts, review checklist, and disclosed score.
- Parameterized SQLite persistence and correction-aware PDF/CSV/JSON exports.

Stack: Python, Streamlit, Scikit-learn, Pandas, NumPy, PyMuPDF, python-docx,
Plotly, SQLite, ReportLab, Joblib, Pytest, and optional Sentence Transformers.

## Structure and architecture

```text
app.py                    Streamlit interface and six navigation sections
config.py                 Limits, paths, model name, thresholds and score weights
core/                     Parsing, Bloom, similarity, mapping, quality, review,
                          pipeline and report generation
database/db.py            SQLite schema, transactional save and reload
ml/train_model.py         Supervised training and measured evaluation
ml/models/                Local model artifacts
utils/                    Text normalization and shared helpers
data/                     Sample paper, syllabus and training CSV
scripts/demo.py            End-to-end offline demonstration
scripts/cache_model.py     Optional model download
reports/                  Generated demo exports
tests/                    Unit, UI and opt-in semantic integration tests
docs/                     Synopsis, architecture, testing and evaluation
.streamlit/config.toml    Theme and local server settings
```

Flow: upload → validate/extract → editable questions/units → analysis pipeline →
metrics/dashboard → teacher corrections → SQLite and exports. All exports use
the same corrected analysis representation. See [architecture diagrams](docs/architecture.md)
and [project synopsis](docs/project_synopsis.md).

## Quality score

The prototype score is `sum(weight × component)`, where components range from 0
to 1: coverage 30, mapping 20, uniqueness 20, unit balance 10, cognitive balance
10, marks completeness 10. Coverage is covered units / all units; mapping is
mapped questions / all questions; uniqueness is 1 minus the fraction of questions
in active duplicate pairs; unit and cognitive balance are 1 minus their largest
category's fraction of all questions; marks completeness is questions with known
marks / all questions. Dismissed pairs do not reduce uniqueness. Weights are in
`config.py`; raw measurements remain visible. This is not an officially validated
academic quality measurement.

## Limits, privacy and future work

Bloom estimates describe cognitive demand, not student difficulty. Verb support
and ML probabilities are not validated confidence. Similarity does not prove
duplication or conceptual syllabus coverage; teachers must review findings.
The sample training labels need expert review before academic reuse.

Limits: 10 MB per upload, 100 PDF pages, 200 questions, and bounded text lengths.
OCR, arbitrary complex paper layouts, automatic DOCX list numbering, multiuser
administration, and academic validation are outside this prototype's scope.
Use ordinary 20–100 question papers and correct extraction when needed. Installed
dependency ranges are not a lockfile; fresh environments can resolve newer versions.

Raw uploaded documents are not saved. Extracted text, corrections, findings and
metrics are persisted locally in `database/examlens.sqlite3`; exported reports also
contain question text. Model downloads are optional; no external AI inference API
receives uploaded documents.

Future improvements: independently annotated evaluation data, expert agreement
studies, calibrated thresholds, richer paper-layout parsing, OCR, schema migrations,
and measured CPU runtime/memory benchmarks. No unmeasured performance guarantee
or university endorsement is implied.
