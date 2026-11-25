# ExamLens — Question Paper Analyzer

ExamLens is a Python MCA minor project that helps a teacher review a question
paper against its syllabus. It runs locally using Streamlit and SQLite.

## What it does

1. Extracts questions and marks from PDF, DOCX, or TXT files.
2. Estimates each question's Bloom level: Remember, Understand, Apply, Analyze,
   Evaluate, or Create.
3. Finds exact repeats and potentially similar questions.
4. Matches questions to syllabus units and leaves weak matches unassigned.
5. Shows counts, charts, and an explainable prototype quality score.
6. Lets teachers correct results, save analyses, and download PDF/CSV/JSON reports.

## Run on this computer

```bash
cd /home/ubuntu/Desktop/Me/kalyani/kalyani-project/exam-lens
source .venv/bin/activate
python -m streamlit run app.py
```

Open **http://localhost:8501**. Keep the terminal open; **Ctrl+C** stops the app.
Use `python -m streamlit run app.py`, rather than the editor's Run Python File button.
If 8501 is occupied, use `python -m streamlit run app.py --server.port 8502`
and open http://localhost:8502.

## First-time setup

Use **Python 3.11 or newer**. On Ubuntu, install Python's venv and pip packages
if needed: `sudo apt install python3-venv python3-pip`.
Then, from your project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

No API key, GPU, login, or database server is needed. The project directory must
be writable. SQLite tables are created automatically.

History and PDF reports display dates as `DD MM YYYY` with local 12-hour time
(India). The display timezone is set by `DISPLAY_TIMEZONE` in `config.py`.

## Five-minute demonstration

1. Open **Dashboard** to see the starting instructions.
2. Open **Upload & Analyze**. Upload both documents and click
   **Extract uploaded documents**, or click **Prepare sample documents**.
3. Check the questions and syllabus. Keep the default settings and click
   **Analyze & save locally**.
4. Visit **Bloom Analysis**, **Duplicate Detection**, and **Syllabus Coverage**.
   Edit a result and use the relevant **Apply & save** button.
5. Open **Reports & History** to download a report or reopen a saved analysis.

PDFs for upload testing are in `output/pdf/sample_question_paper.pdf` and
`output/pdf/sample_syllabus.pdf`. TXT versions are in `data/`.
The sample contains 34 questions and five units. Default TF-IDF analysis produces
31 mapped questions, three unassigned questions, and one candidate duplicate pair
in the verified environment. These are authored samples, not official exam papers.

## How to explain the project in a viva

The main flow is:

**Upload → Extract text → Edit questions → Analyze → Review → Save and export**

| Part | Simple explanation | Main file |
|---|---|---|
| Interface | Streamlit displays uploads, tables, charts, and buttons | `app.py` |
| Extraction | PyMuPDF reads PDFs, python-docx reads Word files, and regular expressions separate numbered questions | `core/document_parser.py`, `core/question_extractor.py` |
| Bloom rules | Action verbs suggest a thinking level: “define” suggests Remember, “design” suggests Create | `core/bloom_classifier.py` |
| Similarity | TF-IDF gives words numerical weights; cosine similarity compares their vectors | `core/similarity_engine.py` |
| Coverage | Questions are compared with syllabus units/topics; weak matches stay unassigned | `core/syllabus_mapper.py` |
| Analysis | One pipeline combines predictions, duplicates, coverage, and quality measurements | `core/pipeline.py`, `core/quality_analyzer.py` |
| Corrections | Teacher edits update results while retaining the original predictions | `core/review.py` |
| Storage | SQLite saves related records and reopens them later | `database/db.py` |
| Reports | PDF, CSV, and JSON use the same saved and corrected results | `core/report_generator.py` |

Start learning with `app.py` → `core/pipeline.py` → the analysis modules →
`database/db.py`. Each module has a small responsibility. See
[architecture](docs/architecture.md) for the data flow and
[project synopsis](docs/project_synopsis.md) for submission material.

## Optional local Bloom classifier

Question matching uses **local TF-IDF**. No external model downloads are needed.
The default Bloom classification uses verb rules. To train the optional local
TF-IDF + Logistic Regression classifier on the authored CSV, run:

```bash
python -m ml.train_model
```

Open **Advanced settings (optional)** in Upload & Analyze and select
**Use the trained local Bloom classifier when available**. The script saves its
model and measured evaluation results in `ml/models/`. Load only trusted local
model artifacts. The small demo holdout achieved 72.7% accuracy on 22 examples;
this is not evidence of real-world academic accuracy.

Advanced settings also contain the matching thresholds. The initial duplicate
threshold is 0.70 and the unit-match threshold is 0.14. Higher values require
stronger matches; adjust them for actual course material. TF-IDF can miss
paraphrases that use different words for the same idea.

See [evaluation](docs/evaluation.md) for the difference between verb rules and
learned classification.

## Tests and command-line sample

```bash
python -m compileall -q app.py config.py core database ml utils scripts tests
python -m pytest -q
python scripts/demo.py
```

The demo verifies database reload and writes PDF/CSV/JSON into `reports/`.
Each run creates a saved session and replaces the generated sample reports.
See [testing](docs/testing.md) for test coverage and verification records.

## Quality score, limits, and privacy

The score is a prototype estimate, not an official grade. It adds six components
between 0 and 1, multiplied by their weights: unit coverage (30), mapped questions
(20), uniqueness (20), unit balance (10), Bloom balance (10), and known marks (10).
The dashboard's **How the heuristic is calculated** section shows the formula
and component values. Defaults and limits live in `config.py`.

Bloom levels estimate cognitive demand, not student difficulty. A similarity
score does not prove duplication or syllabus coverage. Review all suggestions.
The demonstration training labels need expert review before academic reuse.

The app accepts up to 10 MB per file, 100 PDF pages, and 200 questions. Scanned
PDFs need external OCR. Complex numbering may need manual correction. Ordinary
20–100-question English papers are the intended use case.

Documents are processed locally. Raw uploads are not saved; extracted text and
results are stored in `database/examlens.sqlite3`. Exports contain question text.
Internet is needed to install packages; analysis and local classifier training
work offline after setup. The default server listens on `127.0.0.1`.

Future work: expert-labelled evaluation data, improved document parsing, OCR,
and measured performance on different laptops.
