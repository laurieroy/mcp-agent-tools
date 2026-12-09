"""Read-only SQLite query tool."""

import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from src.server.tools.errors import ToolInputError

DB_PATH = Path(__file__).resolve().parents[3] / "data" / "enterprise_ops.db"
MAX_ROWS = 100
MAX_OUTPUT_BYTES = 8192
MAX_QUERY_LENGTH = 4096
MAX_QUERY_SECONDS = 1.0
PROGRESS_STEPS = 1000
TRUNCATED = "[Results truncated]"
SQL_INPUT_ERRORS = (
    "no such table:",
    "no such column:",
    "no such function:",
    "ambiguous column name:",
    "near ",
    "incomplete input",
)

FORBIDDEN_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|ATTACH|DETACH|CREATE|REPLACE|PRAGMA|VACUUM)\b",
    re.IGNORECASE,
)
QUOTED_TOKEN = re.compile(r"""'(?:[^']|'')*'|"(?:[^"]|"")*"|`(?:[^`]|``)*`|\[[^\]]*\]""")


def validate_sql(sql_query: str) -> None:
    """Raise ToolInputError unless the query is a single read-only SELECT statement."""
    if len(sql_query) > MAX_QUERY_LENGTH:
        raise ToolInputError("Query is too long.")
    query = sql_query.strip()
    if query.endswith(";"):
        query = query[:-1].strip()
    if not query:
        raise ToolInputError("Query is empty.")
    query = QUOTED_TOKEN.sub("''", query)
    if ";" in query:
        raise ToolInputError("Multiple statements are not allowed.")
    if "--" in query or "/*" in query:
        raise ToolInputError("SQL comments are not allowed.")
    if not re.match(r"^SELECT\b", query, re.IGNORECASE):
        raise ToolInputError("Only SELECT queries are allowed.")
    match = FORBIDDEN_KEYWORDS.search(query)
    if match:
        raise ToolInputError(f"Forbidden keyword: {match.group(1).upper()}")


def query_database(sql_query: str, db_path: Path = DB_PATH) -> str:
    """Run a validated read-only SELECT against the enterprise ops database.

    Returns rows formatted as a pipe-separated table with a header line.
    """
    validate_sql(sql_query)
    uri = f"file:{db_path}?mode=ro"
    deadline = time.monotonic() + MAX_QUERY_SECONDS
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, MAX_OUTPUT_BYTES)
        conn.set_progress_handler(lambda: time.monotonic() > deadline, PROGRESS_STEPS)
        try:
            cursor = conn.execute(sql_query)
            columns = [d[0] for d in cursor.description or []]
            rows = cursor.fetchmany(MAX_ROWS + 1)
        except sqlite3.OperationalError as exc:
            if "interrupted" in str(exc):
                raise ToolInputError("Query took too long.") from None
            if str(exc).startswith(SQL_INPUT_ERRORS):
                raise ToolInputError(f"SQL error: {exc}") from None
            raise
    if not rows:
        return "No rows returned."
    lines = [" | ".join(columns)]
    used = len(lines[0].encode("utf-8"))
    if used + len(TRUNCATED.encode("utf-8")) + 1 > MAX_OUTPUT_BYTES:
        raise ToolInputError("Column names exceed the output limit.")
    for row in rows[:MAX_ROWS]:
        line = " | ".join(str(v) for v in row)
        size = len(line.encode("utf-8")) + 1
        if used + size + len(TRUNCATED.encode("utf-8")) + 1 > MAX_OUTPUT_BYTES:
            lines.append(TRUNCATED)
            break
        lines.append(line)
        used += size
    else:
        if len(rows) > MAX_ROWS:
            lines.append(TRUNCATED)
    return "\n".join(lines)
