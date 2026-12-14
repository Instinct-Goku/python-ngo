"""Apply docs/schema.sql.

Run once with a role that can create extensions and tables:

    python -m app.database.migrate

Startup does not migrate. The API role does not need to own the schema.
Re-running is a no-op when users, payments, and events all exist.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import psycopg

from app.core.config import get_settings

logger = logging.getLogger("app.database.migrate")

_TABLES = ("users", "payments", "events")


def schema_path() -> Path:
    """Locate docs/schema.sql by walking up from this file."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "docs" / "schema.sql"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("docs/schema.sql not found")


def _split_sql(script: str) -> list[str]:
    """Split a SQL script on semicolons, keeping dollar-quoted function bodies intact."""
    statements: list[str] = []
    buf: list[str] = []
    index = 0
    length = len(script)
    dollar: str | None = None

    def flush() -> None:
        text = "".join(buf).strip()
        buf.clear()
        if text:
            statements.append(text)

    while index < length:
        if dollar is not None:
            if script.startswith(dollar, index):
                buf.append(dollar)
                index += len(dollar)
                dollar = None
            else:
                buf.append(script[index])
                index += 1
            continue

        char = script[index]
        nxt = script[index + 1] if index + 1 < length else ""

        if char == "-" and nxt == "-":
            index += 2
            while index < length and script[index] != "\n":
                index += 1
            continue

        if char == "/" and nxt == "*":
            end = script.find("*/", index + 2)
            if end == -1:
                raise ValueError("Unterminated block comment in schema.sql")
            index = end + 2
            continue

        if char == "'":
            buf.append(char)
            index += 1
            while index < length:
                buf.append(script[index])
                if script[index] == "'":
                    if index + 1 < length and script[index + 1] == "'":
                        buf.append(script[index + 1])
                        index += 2
                        continue
                    index += 1
                    break
                index += 1
            else:
                raise ValueError("Unterminated string in schema.sql")
            continue

        if char == "$":
            tag_end = index + 1
            while tag_end < length and (script[tag_end].isalnum() or script[tag_end] == "_"):
                tag_end += 1
            if tag_end < length and script[tag_end] == "$":
                dollar = script[index : tag_end + 1]
                buf.append(dollar)
                index = tag_end + 1
                continue

        if char == ";":
            flush()
            index += 1
            continue

        buf.append(char)
        index += 1

    flush()
    return statements


def _existing_tables(conn: psycopg.Connection) -> list[str]:
    found: list[str] = []
    for name in _TABLES:
        row = conn.execute("SELECT to_regclass(%s)", (f"public.{name}",)).fetchone()
        if row is not None and row[0] is not None:
            found.append(name)
    return found


def apply_schema(database_url: str) -> str:
    """Apply the canonical DDL when the three business tables are absent.

    Returns ``applied`` or ``present``. Raises if the schema is only partly there
    or the script fails. The connection is closed before return.
    """
    statements = _split_sql(schema_path().read_text(encoding="utf-8"))
    with psycopg.connect(database_url, autocommit=False, connect_timeout=5) as conn:
        existing = _existing_tables(conn)
        conn.rollback()
        if len(existing) == len(_TABLES):
            return "present"
        if existing:
            missing = [name for name in _TABLES if name not in existing]
            raise RuntimeError(
                "Database schema is partial. Missing tables: " + ", ".join(missing)
            )
        with conn.transaction():
            for statement in statements:
                conn.execute(statement)
    return "applied"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    settings = get_settings()
    try:
        result = apply_schema(settings.database_url)
    except Exception:
        logger.exception("schema migration failed")
        sys.exit(1)
    if result == "present":
        logger.info("schema already present")
    else:
        logger.info("schema applied")


if __name__ == "__main__":
    main()
