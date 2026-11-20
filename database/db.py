"""Transactional normalized SQLite persistence. No raw uploaded files."""
import json
import sqlite3
from pathlib import Path
from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
 id TEXT PRIMARY KEY, document_name TEXT NOT NULL, created_at TEXT NOT NULL,
 updated_at TEXT NOT NULL, metadata TEXT NOT NULL, summary TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS questions (
 session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
 id TEXT NOT NULL, position INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(session_id,id));
CREATE TABLE IF NOT EXISTS syllabus_units (
 session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
 id TEXT NOT NULL, position INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(session_id,id));
CREATE TABLE IF NOT EXISTS classifications (
 session_id TEXT NOT NULL, question_id TEXT NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(session_id,question_id), FOREIGN KEY(session_id,question_id) REFERENCES questions(session_id,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS similar_pairs (
 session_id TEXT NOT NULL, question_a TEXT NOT NULL, question_b TEXT NOT NULL, position INTEGER NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(session_id,question_a,question_b),
 FOREIGN KEY(session_id,question_a) REFERENCES questions(session_id,id) ON DELETE CASCADE,
 FOREIGN KEY(session_id,question_b) REFERENCES questions(session_id,id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS mappings (
 session_id TEXT NOT NULL, question_id TEXT NOT NULL, unit_id TEXT, payload TEXT NOT NULL,
 PRIMARY KEY(session_id,question_id),
 FOREIGN KEY(session_id,question_id) REFERENCES questions(session_id,id) ON DELETE CASCADE,
 FOREIGN KEY(session_id,unit_id) REFERENCES syllabus_units(session_id,id));
"""
COLLECTIONS = {"questions", "units", "classifications", "pairs", "mappings", "summary"}


def connect(path=DB_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.execute("PRAGMA foreign_keys = ON")
    db.row_factory = sqlite3.Row
    return db


def init_db(path=DB_PATH):
    with connect(path) as db:
        db.executescript(SCHEMA)
    db.close()


def save_analysis(analysis: dict, path=DB_PATH) -> str:
    init_db(path)
    sid = analysis["id"]
    metadata = {k: v for k, v in analysis.items() if k not in COLLECTIONS}
    db = connect(path)
    try:
        with db:
            db.execute("INSERT INTO sessions VALUES (?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                       "document_name=excluded.document_name,updated_at=excluded.updated_at,metadata=excluded.metadata,summary=excluded.summary",
                       (sid, analysis["document_name"], analysis["created_at"], analysis["updated_at"],
                        json.dumps(metadata, allow_nan=False), json.dumps(analysis["summary"], allow_nan=False)))
            for table in ("mappings", "similar_pairs", "classifications", "questions", "syllabus_units"):
                db.execute(f"DELETE FROM {table} WHERE session_id=?", (sid,))
            for key, table in (("questions", "questions"), ("units", "syllabus_units")):
                db.executemany(f"INSERT INTO {table} VALUES (?,?,?,?)",
                               [(sid, x["id"], i, json.dumps(x, allow_nan=False)) for i, x in enumerate(analysis[key])])
            db.executemany("INSERT INTO classifications VALUES (?,?,?)",
                           [(sid, x["question_id"], json.dumps(x, allow_nan=False)) for x in analysis["classifications"]])
            db.executemany("INSERT INTO similar_pairs VALUES (?,?,?,?,?)",
                           [(sid, x["question_a"], x["question_b"], i, json.dumps(x, allow_nan=False)) for i, x in enumerate(analysis["pairs"])])
            db.executemany("INSERT INTO mappings VALUES (?,?,?,?)",
                           [(sid, x["question_id"], x["unit_id"], json.dumps(x, allow_nan=False)) for x in analysis["mappings"]])
    finally:
        db.close()
    return sid


def list_analyses(path=DB_PATH) -> list[dict]:
    init_db(path)
    db = connect(path)
    try:
        rows = db.execute("SELECT id,document_name,created_at,updated_at,summary FROM sessions ORDER BY updated_at DESC").fetchall()
        return [dict(row) | {"summary": json.loads(row["summary"])} for row in rows]
    finally:
        db.close()


def load_analysis(session_id: str, path=DB_PATH) -> dict | None:
    init_db(path)
    db = connect(path)
    try:
        row = db.execute("SELECT metadata,summary FROM sessions WHERE id=?", (session_id,)).fetchone()
        if row is None:
            return None
        result = json.loads(row["metadata"])
        result["summary"] = json.loads(row["summary"])
        for key, table, order in (("questions", "questions", "position"), ("units", "syllabus_units", "position"),
                                  ("classifications", "classifications", "question_id"), ("pairs", "similar_pairs", "position"),
                                  ("mappings", "mappings", "question_id")):
            result[key] = [json.loads(x["payload"]) for x in db.execute(
                f"SELECT payload FROM {table} WHERE session_id=? ORDER BY {order}", (session_id,))]
        return result
    finally:
        db.close()
