# Testing and verification

## Current verification — 25 November 2026

- Source compilation and `git diff --check` passed.
- `python -m pytest -q`: **66 passed**, with no optional model test skipped.
- History and PDF dates use `DD MM YYYY` and local 12-hour time. Tests cover
  timezone conversion, midnight date changes, legacy timestamps and missing values.
  The updated PDF date line was rendered and inspected.
- The application now uses local TF-IDF matching. The pretrained model loader,
  download script, matching selector, download checkbox, optional dependency file,
  and model-dependent integration test have been removed.
- The optional locally trained Bloom classifier remains covered by tests.
- Old saved matching-method labels are accepted for compatibility. Reprocessing
  uses TF-IDF with current thresholds and a warning; stored historical findings
  remain readable.
- UI tests use temporary SQLite databases. They do not add sample records to the
  user's database.
- Browser appearance was not visually verified during this update. Streamlit
  AppTest executes the widgets and Python code rather than a browser renderer.

## Reproduce

From the project root with the virtual environment activated:

```bash
python -m compileall -q app.py config.py core database ml utils scripts tests
python -m pytest -q
python -m pip check
```

No test needs internet access, a downloaded model, an API key, or a GPU.

To train the optional local Bloom classifier and start the application:

```bash
python -m ml.train_model
python -m streamlit run app.py
```

## Test coverage

| Area | Checks |
|---|---|
| Documents | TXT normalization, text PDF, scanned/empty PDF warning, DOCX table order, corrupt/empty/oversized/unsupported files |
| Questions | Numbering patterns, lettered subquestions, multiline text, marks, original text and invalid marks |
| Bloom | Six rule levels, custom verbs, missing-model fallback, training, holdout evaluation and prediction |
| Similarity | Exact and lexical matches, unique pairs, ordering, no self-comparison, symmetric matrix, cross-comparison, empty vocabulary, invalid thresholds and legacy method labels |
| Syllabus | Unit/topic parsing, plural normalization, known mappings, unassigned questions and invalid thresholds |
| Quality/review | Counts, score formula, uneven coverage, missing marks and teacher corrections |
| Database | Save/load/reopen/update, parameterized user values, foreign keys and rollback |
| Reports | Corrected CSV/JSON/PDF, original predictions, long text, escaping and formula-safe CSV |
| Streamlit | Empty dashboard, six pages, preparation/analysis, question edits/additions/deletions, corrections, exports, local Bloom option and history reopening |

## Manual sample check

Use the two PDFs in `output/pdf/` under **Upload & Analyze**, or select
**Prepare sample documents**. Analyze with default settings and check:

| Measurement | Expected sample result |
|---|---:|
| Questions | 34 |
| Known marks | 155 |
| Questions missing marks | 1 |
| Mapped questions | 31 |
| Unassigned questions | 3 |
| Covered units | 5 / 5 |
| Candidate duplicate pairs | 1 |
| Prototype quality score | 88.2 / 100 |

The exact repeated supervised-learning question should be detected. A differently
worded advantages/benefits pair may be missed by TF-IDF; this is a limitation,
not a promise of semantic understanding. The three science questions should stay
unassigned. These synthetic examples do not establish general academic accuracy.

`python scripts/demo.py` also runs the complete sample, verifies SQLite reload,
and generates PDF/CSV/JSON in `reports/`. Running this command adds a saved sample
session to the real local database. The automated tests use temporary databases
instead.

## PDF layout check

Report tests reopen PDFs, check their text, and exercise long text and corrections.
For a separate visual inspection after changing report layout, generate a report
and render all pages with:

```bash
pdftoppm -scale-to 1100 -png reports/sample_analysis.pdf /tmp/examlens-report
```

Inspect for clipped text, missing glyphs, overlapping content, repeated headers,
and page breaks. Earlier layout checks do not establish that a changed report
still renders correctly.

## Limits

The tests cover common formats and English examples, not every university paper
layout. OCR is outside scope. Automatically numbered DOCX lists can need manual
correction. There is no independently annotated accuracy benchmark, calibrated
confidence, usability study, or guaranteed latency. See `docs/evaluation.md` for
the interpretation of the small supervised-model evaluation.
