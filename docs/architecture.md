# Architecture

ExamLens uses independently testable Python services around a single JSON-serializable analysis record. Streamlit coordinates user input and review. There is no external inference API and no cloud database.

```mermaid
flowchart TD
    A[Teacher uploads PDF / DOCX / TXT] --> B[Validate type, size and extracted text]
    B --> C[PyMuPDF / python-docx / UTF-8 decoder]
    C --> D[Question parser and unit/topic parser]
    D --> E[Editable question and syllabus preview]
    E --> F[Analysis pipeline]
    F --> G[Bloom verb rules or local supervised model]
    F --> H[TF-IDF or cached MiniLM embeddings]
    H --> I[Unique candidate pairs]
    H --> J[Thresholded unit/topic mappings]
    G --> K[Shared analysis record]
    I --> K
    J --> K
    K --> L[Raw metrics and heuristic checklist]
    L --> M[Dashboard and teacher review]
    M --> N[Corrections retain original predictions]
    N --> L
    N --> O[Transactional SQLite save]
    O --> P[History reload]
    P --> M
    L --> Q[PDF / CSV / JSON exports]
```

## Module boundaries

- `document_parser` accepts bytes and a filename and returns bounded normalized text or an actionable `DocumentError`.
- `question_extractor` preserves original extracted blocks and produces editable question text, IDs, paper numbers, normalized text and optional marks. Questions are validated again after edits.
- `bloom_classifier` returns the current/initial level, rationale, method, qualitative support or an uncalibrated learned probability, and correction status.
- `similarity_engine` owns the chosen backend, lazy model loading, bounded embedding cache, pair generation and visible fallback warning. Its resource is shared with `st.cache_resource`. An internal lock protects the embedding cache across reruns.
- `syllabus_mapper` parses units and topics, compares questions against unit titles, topics and combined descriptions, and keeps the best match above the configured threshold. Otherwise, assignment is null.
- `pipeline` builds the analysis record and `refresh_summary` regenerates metrics from current values. If semantic encoding fails during a run, pairs/mappings are recomputed using consistent TF-IDF defaults.
- `review` deep-copies the result, applies validated corrections and refreshes metrics. A failed save does not replace the displayed result.
- `quality_analyzer` derives counts, marks, distributions, checklist and score components. Default weights live in `config.py`.
- `db` uses six related tables. Core identifiers and links are relational; each row's JSON payload retains all NLP rationale and prediction provenance without introducing a complex ORM.
- `report_generator` produces reports from that same corrected representation. No independently fabricated chart or report data exists.

## SQLite relationships

```mermaid
erDiagram
    SESSIONS ||--o{ QUESTIONS : contains
    SESSIONS ||--o{ SYLLABUS_UNITS : contains
    QUESTIONS ||--|| CLASSIFICATIONS : has
    QUESTIONS ||--|| MAPPINGS : has
    SYLLABUS_UNITS o|--o{ MAPPINGS : assigned_to
    QUESTIONS ||--o{ SIMILAR_PAIRS : question_a
    QUESTIONS ||--o{ SIMILAR_PAIRS : question_b
    SESSIONS {
        text id PK
        text document_name
        text created_at
        text updated_at
        text metadata
        text summary
    }
    QUESTIONS {
        text session_id PK,FK
        text id PK
        integer position
        text payload
    }
    SYLLABUS_UNITS {
        text session_id PK,FK
        text id PK
        integer position
        text payload
    }
    CLASSIFICATIONS {
        text session_id PK,FK
        text question_id PK,FK
        text payload
    }
    MAPPINGS {
        text session_id PK,FK
        text question_id PK,FK
        text unit_id FK
        text payload
    }
    SIMILAR_PAIRS {
        text session_id PK,FK
        text question_a PK,FK
        text question_b PK,FK
        integer position
        text payload
    }
```

Schema creation is idempotent. Each save inserts/updates the session and replaces dependent rows inside one transaction. Unit and question links use composite foreign keys to prevent cross-session references. Unknown unit references cause rollback. Connections are short-lived and foreign keys are explicitly enabled. Uploaded filenames are stored only as display metadata, never interpolated into paths or SQL values.

## Analysis representation and correction flow

The result includes `schema_version`, UUID, UTC timestamps, document names, question/unit lists, classifications, candidate pairs with review states, mappings, actual/requested methods, thresholds, warnings and summary. Original text remains alongside edits. `predicted_level` and `predicted_unit_id` preserve machine predictions. Teacher changes alter current values and set `corrected`; the original probability, match score and topic remain machine provenance.

```mermaid
sequenceDiagram
    participant T as Teacher
    participant U as Streamlit
    participant R as Review service
    participant Q as Quality analyzer
    participant D as SQLite
    participant X as Exporter
    T->>U: Edit level / unit / pair state and Apply & save
    U->>R: Validated corrections
    R->>Q: Current corrected result
    Q-->>R: Recomputed summary
    R-->>U: Updated result with original predictions
    U->>D: Atomic save
    D-->>U: Commit succeeded
    U->>U: Replace session-state result
    T->>U: Download report
    U->>X: Same corrected result
    X-->>T: PDF / CSV / JSON
```

## Resource and privacy decisions

Default processing is offline TF-IDF. Optional MiniLM loads only on a semantic request and uses CPU. Model files may be downloaded with explicit UI opt-in; question text is not sent to Hugging Face. The in-memory embedding cache holds at most approximately 1,500 distinct texts before clearing. Pairwise work is bounded at 200 questions (19,900 unique pairs). Input limits constrain parser/matrix memory; no measured latency guarantee is made.

Streamlit's export cache is bounded to eight entries. Uploaded files are never persisted as raw bytes. The SQLite database and reports contain extracted content and should remain within the local teacher's workspace. Version one has no schema migration framework, concurrent multiuser administration or historical correction-event log; it preserves current values and original predictions.
