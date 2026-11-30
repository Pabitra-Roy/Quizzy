"""SQLite connection helpers used by the Flask application."""
import sqlite3
from contextlib import contextmanager

from flask import current_app, g


def get_db():
    """Return the per-request SQLite connection (autocommit; see transaction())."""
    if "db" not in g:
        conn = sqlite3.connect(
            current_app.config["DATABASE"],
            timeout=15,
            isolation_level=None,  # we manage transactions explicitly
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn):
    """Run a block inside BEGIN IMMEDIATE ... COMMIT (ROLLBACK on error).

    BEGIN IMMEDIATE takes the write lock up front, so concurrent requests that
    touch the same quiz attempt are serialised. This is what prevents duplicate
    submissions and double advancement.
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def init_app(app):
    app.teardown_appcontext(close_db)
