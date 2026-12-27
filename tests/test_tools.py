import sqlite3

import pytest

from pitwall.tools import call_tool, check_query, connect_read_only, describe_table, run_sql


@pytest.mark.parametrize("q", [
    "DELETE FROM drivers",
    "DROP TABLE drivers",
    "SELECT 1; DROP TABLE drivers",
    "UPDATE drivers SET surname='x'",
    "PRAGMA table_info(drivers)",
    "",
])
def test_guard_blocks_unsafe_queries(q):
    assert check_query(q) is not None


@pytest.mark.parametrize("q", [
    "SELECT * FROM drivers",
    "select count(*) from results;",
    "WITH w AS (SELECT driverId FROM results) SELECT COUNT(*) FROM w",
])
def test_guard_allows_selects(q):
    assert check_query(q) is None


def test_connection_is_really_read_only(db_path):
    # Even if the guard were bypassed, the database itself must refuse writes.
    conn = connect_read_only(db_path)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM drivers")


def test_run_sql_returns_headers_and_rows(db_path):
    out = run_sql(connect_read_only(db_path), "SELECT surname FROM drivers ORDER BY driverId")
    assert out.splitlines() == ["surname", "Alpha", "Bravo"]


def test_sql_errors_come_back_as_text(db_path):
    out = run_sql(connect_read_only(db_path), "SELECT nope FROM drivers")
    assert out.startswith("SQL error")


def test_describe_rejects_unknown_table(db_path):
    out = describe_table(connect_read_only(db_path), 'drivers"; DROP TABLE drivers; --')
    assert out.startswith("Error: unknown table")


def test_unknown_tool(db_path):
    assert call_tool(connect_read_only(db_path), "rm_rf", {}).startswith("Error")
