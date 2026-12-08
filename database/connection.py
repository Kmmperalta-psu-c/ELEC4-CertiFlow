import sqlite3
from pathlib import Path
from flask import current_app, g


def get_db():
    """Open a database connection when needed."""

    if "db" not in g:
        database_path = Path(
            current_app.config["DATABASE_PATH"]
        )

        database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        g.db = sqlite3.connect(
            str(database_path),
            timeout=10
        )

        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(error=None):
    """Close the database connection."""

    db = g.pop("db", None)

    if db is not None:
        db.close()


def init_db():
    """Initialize the database tables."""

    db = get_db()

    schema_path = Path(__file__).resolve().parent / "schema.sql"

    with schema_path.open("r", encoding="utf-8-sig") as file:
        db.executescript(file.read())

    db.commit()


def init_app(app):
    """Register database functions with Flask."""

    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    def init_db_command():
        init_db()
        print("CertiFlow database initialized successfully.")
