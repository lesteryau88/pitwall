import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))


@pytest.fixture
def db_path(tmp_path):
    """A tiny fake F1 database, so tests never need the real data or an API key."""
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE drivers (driverId INTEGER, surname TEXT)")
        conn.execute("CREATE TABLE results (raceId INTEGER, driverId INTEGER, position INTEGER)")
        conn.executemany("INSERT INTO drivers VALUES (?, ?)", [(1, "Alpha"), (2, "Bravo")])
        conn.executemany("INSERT INTO results VALUES (?, ?, ?)", [(10, 1, 1), (11, 1, 1), (12, 2, 1)])
    return str(path)
