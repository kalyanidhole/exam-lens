from copy import deepcopy
import sqlite3
import pytest
from database.db import save_analysis, load_analysis, list_analyses, connect
from core.review import correct_bloom


def test_roundtrip_update_restart_and_parameterization(analysis, tmp_path):
    path = tmp_path / "analyses.sqlite3"
    analysis["document_name"] = "paper'); DROP TABLE sessions;--"
    sid = save_analysis(analysis, path)
    assert load_analysis(sid, path) == analysis
    corrected = correct_bloom(analysis, {"Q001": "Create"})
    save_analysis(corrected, path)
    assert len(list_analyses(path)) == 1
    assert load_analysis(sid, path) == corrected
    assert load_analysis("' OR 1=1 --", path) is None


def test_transaction_rollback(analysis, tmp_path):
    path = tmp_path / "db.sqlite3"
    sid = save_analysis(analysis, path)
    broken = deepcopy(analysis)
    broken["document_name"] = "Should roll back"
    broken["mappings"][0]["unit_id"] = "DOES_NOT_EXIST"
    with pytest.raises(sqlite3.IntegrityError):
        save_analysis(broken, path)
    assert load_analysis(sid, path) == analysis


def test_foreign_keys(analysis, tmp_path):
    path = tmp_path / "db.sqlite3"
    save_analysis(analysis, path)
    db = connect(path)
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    db.close()
