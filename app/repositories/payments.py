"""SQL for the payments table."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row

PAYMENT_COLUMNS = """
p.id, p.receipt_number, p.user_id, p.amount, p.donation_type,
p.payment_method, p.transaction_reference, p.remarks, p.created_at
"""


def create_payment(conn: Connection, user_id: UUID, receipt_number: str, data: dict) -> dict:
    conn.row_factory = dict_row
    return conn.execute(
        """
        INSERT INTO payments (
            receipt_number, user_id, amount, donation_type, payment_method,
            transaction_reference, remarks
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id, receipt_number, user_id, amount, donation_type,
                  payment_method, transaction_reference, remarks, created_at
        """,
        (
            receipt_number,
            user_id,
            data["amount"],
            data["donation_type"],
            data["payment_method"],
            data["transaction_reference"],
            data["remarks"],
        ),
    ).fetchone()


def _filter_clauses(
    donation_type: str | None,
    payment_method: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    user_id: UUID | None,
) -> tuple[list[str], list[object]]:
    clauses: list[str] = []
    params: list[object] = []
    if donation_type:
        clauses.append("p.donation_type = %s")
        params.append(donation_type)
    if payment_method:
        clauses.append("p.payment_method = %s")
        params.append(payment_method)
    if date_from:
        clauses.append("p.created_at >= %s")
        params.append(date_from)
    if date_to:
        clauses.append("p.created_at <= %s")
        params.append(date_to)
    if user_id:
        clauses.append("p.user_id = %s")
        params.append(user_id)
    return clauses, params


def list_payments(
    conn: Connection,
    page: int,
    page_size: int,
    donation_type: str | None,
    payment_method: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    user_id: UUID | None,
    owner_id: UUID | None = None,
) -> tuple[list[dict], int]:
    conn.row_factory = dict_row
    clauses, params = _filter_clauses(
        donation_type, payment_method, date_from, date_to,
        owner_id if owner_id is not None else user_id,
    )
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = conn.execute(
        f"SELECT count(*) AS count FROM payments p{where}", params
    ).fetchone()["count"]
    offset = (page - 1) * page_size
    items = conn.execute(
        f"""
        SELECT {PAYMENT_COLUMNS}
        FROM payments p{where}
        ORDER BY p.created_at DESC, p.id ASC
        LIMIT %s OFFSET %s
        """,
        [*params, page_size, offset],
    ).fetchall()
    return items, total


def get_payment(conn: Connection, payment_id: UUID) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        f"SELECT {PAYMENT_COLUMNS} FROM payments p WHERE p.id = %s",
        (payment_id,),
    ).fetchone()


def get_payment_receipt_data(conn: Connection, payment_id: UUID) -> dict | None:
    conn.row_factory = dict_row
    return conn.execute(
        f"""
        SELECT {PAYMENT_COLUMNS},
               u.full_name, u.email, u.phone
        FROM payments p
        JOIN users u ON u.id = p.user_id
        WHERE p.id = %s
        """,
        (payment_id,),
    ).fetchone()


def get_summary(
    conn: Connection,
    donation_type: str | None,
    payment_method: str | None,
    date_from: datetime | None,
    date_to: datetime | None,
    user_id: UUID | None,
) -> dict:
    conn.row_factory = dict_row
    clauses, params = _filter_clauses(
        donation_type, payment_method, date_from, date_to, user_id
    )
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    total = conn.execute(
        f"""
        SELECT count(*) AS total_count, coalesce(sum(amount), 0) AS total_amount
        FROM payments p{where}
        """,
        params,
    ).fetchone()
    by_type = conn.execute(
        f"""
        SELECT p.donation_type, count(*) AS count, sum(p.amount) AS amount
        FROM payments p{where}
        GROUP BY p.donation_type
        ORDER BY sum(p.amount) DESC, p.donation_type ASC
        """,
        params,
    ).fetchall()
    by_method = conn.execute(
        f"""
        SELECT p.payment_method, count(*) AS count, sum(p.amount) AS amount
        FROM payments p{where}
        GROUP BY p.payment_method
        ORDER BY sum(p.amount) DESC, p.payment_method ASC
        """,
        params,
    ).fetchall()
    return {"total": total, "by_type": by_type, "by_method": by_method}
