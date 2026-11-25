# Testing and verification

## Simplified interface verification — 25 November 2026

The interface now uses plain page titles, a three-step preparation flow, fewer
initial table columns, and an optional advanced-settings section. The analysis
algorithms, database schema, corrections, and export formats remain available.

- Source compilation and `git diff --check` passed.
- Default `python -m pytest -q`: **59 passed, 1 skipped**.
- UI tests cover all six pages, default TF-IDF analysis, saved corrections,
  report generation, and history reopening. Additional checks verify that editing,
  adding, and deleting questions retains unique IDs and original text when
  internal columns are hidden, and that the optional Bloom-model setting is used.
- A separate offline Streamlit AppTest selected real cached MiniLM and the
  trained Bloom classifier through Advanced settings, analyzed all 34 sample
  questions, found two candidate pairs, and opened Reports & History successfully.
  Its database was temporary; existing saved analyses were not changed.
- Browser appearance was not visually verified during this update. The checks
  above execute Streamlit widgets and Python code rather than a browser renderer.

## Reproduce

```bash
source .venv/bin/activate
python -m compileall -q app.py config.py core database ml utils scripts tests
python -m pytest -q
python scripts/demo.py
python -m ml.train_model
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

From another terminal, `curl --fail http://127.0.0.1:8501/_stcore/health` checks server health. Streamlit AppTest executes the actual script and covers all six navigation sections, the one-click sample, preparation/analysis and history reload. Unit tests use temporary SQLite paths and generated PDF/DOCX fixtures; no network is required.

## Test coverage

| Area | Checks |
|---|---|
| Documents | UTF-8/BOM normalization, text PDF, scanned/empty PDF warning, DOCX table order, unsupported/corrupt/empty/oversized/binary input |
| Questions | Q1, Q.2, numeric and Question prefixes, lettered subquestions, multiline bodies, marks, original text, paragraph fallback, invalid marks |
| Bloom | Six rule examples, custom verbs, low-support default, trusted-local artifact fallback, actual training/evaluation and model prediction |
| Similarity | Exact and lexical matches, sorted unique pairs, no self-comparison, empty vocabulary, bounded thresholds, model/encoding fallback and caching |
| Syllabus | Five units, Roman numerals, topics, singular/plural matching, known assignment, rejected/unassigned text, missing headings and invalid threshold |
| Quality/review | Counts, score formula, uneven units, missing unit, unknown marks, teacher corrections and duplicate dismissal |
| Database | Save/load/reopen/update, SQL-like filename treated as data, unknown session, enabled foreign keys, failed-update rollback |
| Reports | Corrected CSV/JSON/PDF, original predictions, 34 rows, long text pagination, markup escaping, formula-safe CSV |
| Streamlit | Empty dashboard, sample loading, KPIs, six pages, prepare/analyze workflow, report generation and history reopen |

## Optional model integration

Install optional dependencies and cache MiniLM once, then run:

```bash
RUN_SEMANTIC=1 python -m pytest -q -m semantic
```

Without this environment variable, the one real-model integration test is skipped. It never downloads a model; the explicit cache warm-up in README is separate. Unit tests use deterministic test doubles only to exercise caching/fallback, and do not represent those outputs as real semantic predictions.

## PDF verification

`scripts/demo.py` writes all three reports and verifies SQLite reload. Report tests reopen generated PDFs with PyMuPDF, extract expected sections/corrections and exercise long question text. Visual QA renders the actual sample report using:

```bash
pdftoppm -scale-to 1100 -png reports/sample_analysis.pdf /tmp/examlens-report
```

Inspect all rendered pages for clipped content, blank glyphs, overlaps, table headers and page footers. Layout tests alone do not replace visual inspection.

## Known boundaries

The tests cover common formats and the supplied English examples, not arbitrary university document layouts. OCR is outside scope. Automatically numbered DOCX lists may need manual correction. No statistically representative benchmark, usability study, measured latency target, independent semantic ground truth or official marks blueprint exists. See `docs/evaluation.md` for honest interpretation of the small supervised-model evaluation.

## Verification record

The final executed results and sample measurements are recorded below after all implementation changes. See the current test command output when changing dependencies or code; an old verification record does not establish that a changed version still passes.

Verified on **20 November 2026**, using Python **3.11.15** on Ubuntu:

- `python -m compileall -q -x '/\.venv/' .` completed successfully on the project source (virtual-environment dependencies excluded).
- Default `python -m pytest -q`: **57 passed, 1 skipped**. The skip is the intentionally opt-in real-model test.
- `HF_HUB_OFFLINE=1 RUN_SEMANTIC=1 python -m pytest -q`: **58 passed in 8.60 seconds**, including the real cached MiniLM model. This is test-suite elapsed time, not an application response-time promise.
- `python -m pip check`: **No broken requirements found**.
- Streamlit started on `127.0.0.1:8501`; `/_stcore/health` returned **ok**.
- Streamlit AppTest executed all six sections, sample preparation/analysis, teacher edits to all three review tables, persistence/reopening, exports and reopening history in a fresh app session.
- Native browser preview could not be opened because the browser access host was unavailable. Dashboard appearance and responsive rendering were therefore **not visually verified in a browser**; the UI execution checks above passed.
- All seven pages of each final sample PDF (baseline and semantic) were rendered and visually inspected after pagination improvements. PDF content tests also passed for long text and teacher corrections.
- A complete baseline sample and a separate semantic-plus-ML sample generated CSV, JSON and PDF files, saved to SQLite, and reloaded correctly. Only the two verified sample sessions were retained after implementation QA cleanup.

| Sample measurement | TF-IDF + verb baseline | MiniLM + demonstration Bloom ML |
|---|---:|---:|
| Questions | 34 | 34 |
| Known marks | 155 | 155 |
| Questions missing marks | 1 | 1 |
| Mapped questions | 31 | 31 |
| Unassigned science questions | 3 | 3 |
| Covered units | 5 / 5 | 5 / 5 |
| Candidate duplicate pairs | 1 | 2 |
| Prototype heuristic | 88.2 / 100 | 87.9 / 100 |

The semantic sample found both the exact supervised-learning repeat and the advantages/benefits paraphrase. Both samples mapped the subject questions to the intended units and left the three science questions unassigned. This is a demonstration coherence check, not a statistically representative mapping benchmark. Different Bloom distributions reflect actual baseline/model outputs; neither should be treated as expert ground truth.

Key installed package versions: Streamlit 1.67.0, Scikit-learn 1.9.1, Pandas 2.3.3, NumPy 2.4.6, PyMuPDF 1.28.2, python-docx 1.2.0, Plotly 6.9.0, ReportLab 4.5.1, Pytest 9.2.0, Joblib 1.6.0, Sentence Transformers 5.7.0, Transformers 5.23.0 and CPU PyTorch 2.15.0+cpu.

The temporary QA server was stopped after verification. Use the launch command in README to run your own demonstration.
