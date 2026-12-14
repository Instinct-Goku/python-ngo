"""SQL for the events table."""

from datetime import datetime
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row

EVENT_COLUMNS = """
id, title, description, event_type, location, start_date, end_date,
status, created_by, created_at, updated_at
"""


def create_event(conn: Connection, created_by: UUID, data: dict) -> dict:
    conn.row_factory = dict_row
    return conn.execute(
        """
        INSERT INTO events (
            title, description, event_type, location, start_date, end_date, status, created_by
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING
            id, title, description, event_type, location, start_date, end_date,
            status, created_by, created_at, updated_at
        """,
        (
            data["title"], data["description"], data["event_type"], data["location"],
            data["start_date"], data["end_date"], data["status"], created_by,
        ),
    ).fetchone()


def get_event(conn: Connection, event_id: UUID) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        f"SELECT {EVENT_COLUMNS} FROM events WHERE id = %s",
        (event_id,),
    ).fetchone()


def update_event(conn: Connection, event_id: UUID, data: dict) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        """
        UPDATE events
        SET title = %s, description = %s, event_type = %s, location = %s,
            start_date = %s, end_date = %s, status = %s
        WHERE id = %s
        RETURNING
            id, title, description, event_type, location, start_date, end_date,
            status, created_by, created_at, updated_at
        """,
        (
            data["title"], data["description"], data["event_type"], data["location"],
            data["start_date"], data["end_date"], data["status"], event_id,
        ),
    ).fetchone()


def delete_event(conn: Connection, event_id: UUID) -> bool:
    row = conn.execute("DELETE FROM events WHERE id = %s RETURNING id", (event_id,))
    return row.fetchone() is not None


def list_events(
    conn: Connection,
    page: int,
    page_size: int,
    status_filter: str | None,
    event_type: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    client_only: bool,
) -> tuple[list[dict], int]:
    conn.row_factory = dict_row
    clauses: list[str] = []
    params: list[object] = []
    if client_only:
        if status_filter:
            clauses.append("status = %s")
            params.append(status_filter)
        else:
            clauses.append("status IN ('PUBLISHED', 'CANCELLED', 'COMPLETED')")
    elif status_filter:
        clauses.append("status = %s")
        params.append(status_filter)
    if event_type:
        clauses.append("event_type = %s")
        params.append(event_type)
    if date_from:
        clauses.append("start_date >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("start_date <= %s")
        params.append(date_to)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = conn.execute(f"SELECT count(*) AS count FROM events{where}", params).fetchone()["count"]
    offset = (page - 1) * page_size
    items = conn.execute(
        f"""
        SELECT {EVENT_COLUMNS}
        FROM events{where}
        ORDER BY start_date ASC, id ASC
        LIMIT %s OFFSET %s
        """,
        [*params, page_size, offset],
    ).fetchall()
    return items, total


def list_upcoming(
    conn: Connection,
    page: int,
    page_size: int,
    event_type: str | None,
) -> tuple[list[dict], int]:
    conn.row_factory = dict_row
    clauses = ["status = 'PUBLISHED'", "start_date > NOW()"]
    params: list[object] = []
    if event_type:
        clauses.append("event_type = %s")
        params.append(event_type)
    where = " WHERE " + " AND ".join(clauses)
    total = conn.execute(f"SELECT count(*) AS count FROM events{where}", params).fetchone()["count"]
    offset = (page - 1) * page_size
    items = conn.execute(
        f"""
        SELECT {EVENT_COLUMNS}
        FROM events{where}
        ORDER BY start_date ASC, id ASC
        LIMIT %s OFFSET %s
        """,
        [*params, page_size, offset],
    ).fetchall()
    return items, total
