# How ExamLens works

ExamLens has a Streamlit interface, small Python analysis modules, and a local
SQLite database. There is no external inference API or cloud database.

## Main flow

```mermaid
flowchart TD
    A[Upload question paper and syllabus] --> B[Extract and edit text]
    B --> C[Analyze questions]
    C --> D[Bloom levels]
    C --> E[Similar question pairs]
    C --> F[Syllabus unit matches]
    D --> G[Dashboard and teacher corrections]
    E --> G
    F --> G
    G --> H[Save in SQLite]
    H --> I[Reopen history or export PDF / CSV / JSON]
```

## Files to understand

| File | Responsibility |
|---|---|
| `app.py` | Display pages, collect input, and call the Python functions |
| `config.py` | Store paths, limits, thresholds, and quality-score weights |
| `core/document_parser.py` | Validate and read PDF, DOCX, and TXT files |
| `core/question_extractor.py` | Recognize numbered questions, subquestions, and marks |
| `core/bloom_classifier.py` | Estimate Bloom levels using rules or an optional trained model |
| `core/similarity_engine.py` | Compare text using TF-IDF or optional MiniLM embeddings |
| `core/syllabus_mapper.py` | Parse units/topics and match questions above a threshold |
| `core/quality_analyzer.py` | Calculate counts, distributions, observations, and the score |
| `core/pipeline.py` | Combine the analysis steps into one result |
| `core/review.py` | Apply teacher corrections and recalculate the summary |
| `database/db.py` | Create tables, save analyses, and load history |
| `core/report_generator.py` | Export the current analysis |
| `ml/train_model.py` | Train and evaluate the optional Bloom classifier |

## One analysis result

`run_analysis()` returns a dictionary containing question/unit lists, Bloom
classifications, similar pairs, unit mappings, settings, warnings, summary counts,
a session ID, and timestamps. The interface, database, and reports share this
result so corrections appear consistently everywhere.

A weak syllabus match has no assigned unit. Similar pairs start as pending
review; the teacher can confirm or dismiss them. Original text and predictions
are retained beside corrections. Original scores describe machine predictions,
not teacher confidence.

## Database

There are six tables: `sessions`, `questions`, `syllabus_units`, `classifications`,
`similar_pairs`, and `mappings`. Each analysis has a session ID linking its rows.
Question/unit links use foreign keys. Detailed records are stored in JSON payload
columns, while IDs and relationships are stored in ordinary columns.

Saving is a transaction: all related changes succeed together or roll back.
Queries use parameters for user values. History loads the same result structure.
No raw uploaded documents are saved.

## Defaults and optional features

The default uses verb rules and TF-IDF. Advanced settings expose the trained
Bloom model, semantic matching, and thresholds. MiniLM is loaded only when needed,
runs on CPU, and falls back to TF-IDF with a warning if unavailable. The model
resource and embeddings are cached to avoid repeated work. Streamlit also caches
exports. Expensive comparisons are limited to 200 questions.

All processing is local. An explicit first model download obtains public files;
it does not send uploaded text to an external AI service. This is a single-user
prototype without authentication, cloud administration, or database migrations.
