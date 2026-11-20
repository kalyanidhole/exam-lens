"""Streamlit interaction tests use isolated SQLite and no network."""
from streamlit.testing.v1 import AppTest
from config import ROOT
import database.db as database


def isolated_app(monkeypatch, tmp_path):
    path = tmp_path / "ui.sqlite3"
    for name in ("save_analysis", "load_analysis", "list_analyses"):
        original = getattr(database, name)
        monkeypatch.setattr(database, name, lambda *args, _original=original: _original(*args, path=path))
    original_init = database.init_db
    monkeypatch.setattr(database, "init_db", lambda path=path: original_init(path))
    return AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)


def test_sample_and_all_pages(monkeypatch, tmp_path):
    app = isolated_app(monkeypatch, tmp_path).run()
    assert not app.exception
    app.button(key="dashboard_demo").click().run()
    assert not app.exception
    assert app.session_state["analysis"]["summary"]["total_questions"] == 34
    assert len(app.metric) >= 4
    for page in ["Bloom Analysis", "Duplicate Detection", "Syllabus Coverage", "Reports & History", "Upload & Analyze"]:
        app.radio(key="navigation").set_value(page).run()
        assert not app.exception, page
        assert not app.error, page


def test_prepare_analyze_sample_and_reopen(monkeypatch, tmp_path):
    app = isolated_app(monkeypatch, tmp_path).run()
    app.radio(key="navigation").set_value("Upload & Analyze").run()
    next(b for b in app.button if b.label == "Prepare sample documents").click().run()
    assert not app.exception
    next(b for b in app.button if b.label == "Analyze & save locally").click().run()
    assert not app.exception
    assert not app.error
    assert app.session_state["analysis"]["summary"]["total_questions"] == 34
    sid = app.session_state["analysis"]["id"]
    app.radio(key="navigation").set_value("Reports & History").run()
    assert not app.exception
    next(b for b in app.button if b.label == "Open saved analysis").click().run()
    assert app.session_state["analysis"]["id"] == sid
    restarted = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    restarted.radio(key="navigation").set_value("Reports & History").run()
    assert not restarted.error
    next(b for b in restarted.button if b.label == "Open saved analysis").click().run()
    assert restarted.session_state["analysis"]["id"] == sid


def test_editors_save_corrections_and_history(monkeypatch, tmp_path):
    app = isolated_app(monkeypatch, tmp_path).run()
    app.button(key="dashboard_demo").click().run()
    app.radio(key="navigation").set_value("Bloom Analysis").run()
    analysis = app.session_state["analysis"]
    key = f"bloom_editor_{analysis['id']}_{analysis['updated_at']}"
    app.session_state[key] = {"edited_rows": {0: {"Bloom level": "Create"}}, "added_rows": [], "deleted_rows": []}
    next(b for b in app.button if b.label == "Apply & save Bloom corrections").click().run()
    assert not app.error
    assert app.session_state["analysis"]["classifications"][0]["level"] == "Create"
    app.radio(key="navigation").set_value("Syllabus Coverage").run()
    analysis = app.session_state["analysis"]
    key = f"coverage_{analysis['id']}_{analysis['updated_at']}"
    app.session_state[key] = {"edited_rows": {0: {"Unit": "Unassigned / Needs Review"}}, "added_rows": [], "deleted_rows": []}
    next(b for b in app.button if b.label == "Apply & save unit corrections").click().run()
    assert not app.error
    assert app.session_state["analysis"]["mappings"][0]["unit_id"] is None
    app.radio(key="navigation").set_value("Duplicate Detection").run()
    analysis = app.session_state["analysis"]
    key = f"pairs_{analysis['id']}_{analysis['updated_at']}"
    app.session_state[key] = {"edited_rows": {0: {"Review": "Confirmed"}}, "added_rows": [], "deleted_rows": []}
    next(b for b in app.button if b.label == "Apply & save pair reviews").click().run()
    assert not app.error
    assert app.session_state["analysis"]["summary"]["confirmed_duplicate_pairs"] == 1
    app.radio(key="navigation").set_value("Reports & History").run()
    next(b for b in app.button if b.label == "Open saved analysis").click().run()
    saved = app.session_state["analysis"]
    assert saved["classifications"][0]["level"] == "Create"
    assert saved["mappings"][0]["unit_id"] is None
    assert saved["summary"]["confirmed_duplicate_pairs"] == 1
