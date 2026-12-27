"""Run one read-only SQL query against the F1 database and print the result.

Uses the same guard and read-only connection as the agent, so it can't change any data.

Usage:  python scripts/sql.py "SELECT COUNT(*) FROM races"
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pitwall.tools import connect_read_only, run_sql  # noqa: E402

query = " ".join(sys.argv[1:])
conn = connect_read_only(os.getenv("PITWALL_DB", "data/f1.db"))
print(run_sql(conn, query))
conn.close()
