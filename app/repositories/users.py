"""SQL for the users table."""

from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row


USER_COLUMNS = """
id, full_name, email, phone, password_hash, role, is_active, created_at, updated_at
"""


def create_user(conn: Connection, data: dict) -> dict:
    conn.row_factory = dict_row
    return conn.execute(
        """
        INSERT INTO users (full_name, email, phone, password_hash, role)
        VALUES (%s, %s, %s, %s, 'CLIENT')
        RETURNING id, full_name, email, phone, role, is_active, created_at, updated_at
        """,
        (data["full_name"], data["email"], data["phone"], data["password_hash"]),
    ).fetchone()


def get_user_by_email(conn: Connection, email: str) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        f"SELECT {USER_COLUMNS} FROM users WHERE lower(email) = %s",
        (email.lower(),),
    ).fetchone()


def get_user_by_id(conn: Connection, user_id: UUID) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        f"SELECT {USER_COLUMNS} FROM users WHERE id = %s",
        (user_id,),
    ).fetchone()


def update_user_profile(conn: Connection, user_id: UUID, data: dict) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        """
        UPDATE users
        SET full_name = %s, email = %s, phone = %s
        WHERE id = %s
        RETURNING id, full_name, email, phone, role, is_active, created_at, updated_at
        """,
        (data["full_name"], data["email"].lower(), data["phone"], user_id),
    ).fetchone()


def list_users(
    conn: Connection,
    page: int,
    page_size: int,
    role: str | None,
    is_active: bool | None,
    q: str | None,
) -> tuple[list[dict], int]:
    conn.row_factory = dict_row
    clauses: list[str] = []
    params: list[object] = []
    if role:
        clauses.append("role = %s")
        params.append(role)
    if is_active is not None:
        clauses.append("is_active = %s")
        params.append(is_active)
    if q:
        clauses.append("(full_name ILIKE %s OR email ILIKE %s)")
        params.extend((f"%{q}%", f"%{q}%"))
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = conn.execute(f"SELECT count(*) FROM users{where}", params).fetchone()["count"]
    offset = (page - 1) * page_size
    items = conn.execute(
        f"""
        SELECT id, full_name, email, phone, role, is_active, created_at, updated_at
        FROM users{where}
        ORDER BY created_at DESC, id ASC
        LIMIT %s OFFSET %s
        """,
        [*params, page_size, offset],
    ).fetchall()
    return items, total


def set_user_status(conn: Connection, user_id: UUID, is_active: bool) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        """
        UPDATE users SET is_active = %s WHERE id = %s
        RETURNING id, full_name, email, phone, role, is_active, created_at, updated_at
        """,
        (is_active, user_id),
    ).fetchone()


def count_active_admins(conn: Connection) -> int:
    conn.row_factory = dict_row
    row = conn.execute(
        "SELECT count(*) AS count FROM users WHERE role = 'ADMIN' AND is_active = TRUE"
    ).fetchone()
    return row["count"]
