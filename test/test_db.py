import sqlite3

import pytest

from rapp_tester import db


@pytest.fixture
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "rapp.db"))
    db.init_db()
    return db.DB_PATH


def test_init_db_creates_all_tables(fresh_db):
    with sqlite3.connect(fresh_db) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"test_cases", "test_results", "teiv_cache", "test_executions"} <= tables


def test_init_db_is_idempotent(fresh_db):
    db.init_db()


def test_init_db_adds_missing_column(tmp_path, monkeypatch):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as conn:
        conn.execute(
            "CREATE TABLE test_results (id INTEGER PRIMARY KEY, test_execution_id INTEGER)"
        )
    monkeypatch.setattr(db, "DB_PATH", str(path))
    db.init_db()
    with sqlite3.connect(path) as conn:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(test_results)")}
    assert "cpu_breakdown_json" in cols


def test_test_case_round_trip(fresh_db):
    db.register_test_case("t1", "BANDWIDTH_SCALING", "test_cases/t1.yaml", "urn:odu", "{}")
    assert db.get_test_case("t1")[0] == "test_cases/t1.yaml"
    exec_id = db.record_test_start("t1", "gnb-1", None, "urn:odu")
    row_id = db.record_test_results(exec_id, 1, 100.0, 1.0, 0.0, -80, -10, 20, 50.0, {"a": 1})
    assert row_id == 1


def test_sideload_reregister_keeps_instance_id(fresh_db):
    first = db.register_sideload("id-1", "inoue", "10.0.0.1", 8080)
    second = db.register_sideload("id-2", "inoue", "10.0.0.2", 8080)
    assert first == second == "id-1"
    assert db.get_sideload_ip("id-1") == {"ip_address": "10.0.0.2", "port": 8080}
