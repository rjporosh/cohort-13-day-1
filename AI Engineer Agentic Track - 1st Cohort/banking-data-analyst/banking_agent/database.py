"""SQLite database layer. All queries are fixed, parameterized and read-only at runtime."""
from __future__ import annotations
import os, sqlite3
from pathlib import Path
from contextlib import contextmanager

DEFAULT_DB = Path(os.getenv("BANK_DB_PATH", "data/bankdemo.db"))

@contextmanager
def connect(readonly: bool = True):
    path = DEFAULT_DB.resolve()
    if not path.exists():
        raise FileNotFoundError(f"Database not found: {path}. Run: python -m banking_agent.seed")
    uri = f"file:{path.as_posix()}?mode=ro" if readonly else str(path)
    conn = sqlite3.connect(uri, uri=readonly)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    try:
        yield conn
    finally:
        conn.close()

def rows(sql: str, params: tuple = ()) -> list[dict]:
    with connect() as db:
        return [dict(r) for r in db.execute(sql, params).fetchall()]

def scalar(sql: str, params: tuple = ()):
    result = rows(sql, params)
    return next(iter(result[0].values()), None) if result else None
