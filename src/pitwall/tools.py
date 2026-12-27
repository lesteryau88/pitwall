"""The three tools the agent can call, plus the read-only guard.

Every tool returns a plain string, because that is what goes back to Claude
as a tool_result. Errors are returned as strings too (not raised), so the
agent can read the error and try a different query.
"""

import re
import sqlite3
from pathlib import Path

MAX_ROWS = 200          # cap on rows returned to the model
TIMEOUT_SECONDS = 5     # how long to wait if the database is locked

# Statements we never allow, even inside a SELECT (e.g. "SELECT 1; DROP TABLE x").
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


def connect_read_only(db_path: str | Path) -> sqlite3.Connection:
    """Open SQLite in read-only mode, so even a bad query cannot change data."""
    uri = f"file:{Path(db_path).resolve()}?mode=ro"
    return sqlite3.connect(uri, uri=True, timeout=TIMEOUT_SECONDS)


def check_query(query: str) -> str | None:
    """Return an error message if the query is not allowed, else None."""
    q = query.strip().rstrip(";").strip()
    if not q:
        return "Error: empty query."
    if ";" in q:
        return "Error: only one statement is allowed."
    if not re.match(r"^(select|with)\b", q, re.IGNORECASE):
        return "Error: only SELECT queries are allowed."
    if _FORBIDDEN.search(q):
        return "Error: query contains a forbidden keyword."
    return None


def list_tables(conn: sqlite3.Connection) -> str:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    return "\n".join(r[0] for r in rows) or "(no tables)"


def describe_table(conn: sqlite3.Connection, name: str) -> str:
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    if name not in tables:  # also blocks SQL injection through the table name
        return f"Error: unknown table '{name}'. Call list_tables first."
    cols = conn.execute(f'PRAGMA table_info("{name}")').fetchall()
    col_text = ", ".join(f"{c[1]} {c[2]}" for c in cols)
    sample = conn.execute(f'SELECT * FROM "{name}" LIMIT 3').fetchall()
    sample_text = "\n".join(str(r) for r in sample)
    return f"Columns: {col_text}\nSample rows:\n{sample_text}"


def run_sql(conn: sqlite3.Connection, query: str) -> str:
    problem = check_query(query)
    if problem:
        return problem
    try:
        cur = conn.execute(query)
        headers = [d[0] for d in cur.description or []]
        rows = cur.fetchmany(MAX_ROWS + 1)
    except sqlite3.Error as e:
        return f"SQL error: {e}"
    truncated = len(rows) > MAX_ROWS
    rows = rows[:MAX_ROWS]
    lines = [" | ".join(headers)] + [" | ".join(str(v)
                                                for v in r) for r in rows]
    if truncated:
        lines.append(
            f"(truncated to {MAX_ROWS} rows; add a LIMIT or aggregate)")
    return "\n".join(lines)


# Tool definitions sent to Claude (JSON Schema for each tool's input).
TOOL_SPECS = [
    {
        "name": "list_tables",
        "description": "List all tables in the F1 database.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "describe_table",
        "description": "Show a table's columns and 3 sample rows. Use before querying a table you have not seen.",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Exact table name"}},
            "required": ["name"],
        },
    },
    {
        "name": "run_sql",
        "description": f"Run one read-only SQLite SELECT query. Returns at most {MAX_ROWS} rows.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "A single SELECT statement"}},
            "required": ["query"],
        },
    },
]


def call_tool(conn: sqlite3.Connection, name: str, args: dict) -> str:
    """Dispatch a tool call from Claude to the matching Python function."""
    if name == "list_tables":
        return list_tables(conn)
    if name == "describe_table":
        return describe_table(conn, args.get("name", ""))
    if name == "run_sql":
        return run_sql(conn, args.get("query", ""))
    return f"Error: unknown tool '{name}'."
