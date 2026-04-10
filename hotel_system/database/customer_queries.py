"""
CRUD and search operations for customers.
"""

from __future__ import annotations

from typing import Any, List, Optional

import mysql.connector
from mysql.connector import Error as MySQLError

from database.db import get_connection


def list_customers() -> List[dict[str, Any]]:
    """Return all customers ordered by name."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT id, name, phone, email, id_proof, address, created_at
            FROM customers ORDER BY name
            """
        )
        return cur.fetchall() or []
    finally:
        cur.close()
        conn.close()


def get_customer(customer_id: int) -> Optional[dict[str, Any]]:
    """Return one customer by id."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT id, name, phone, email, id_proof, address, created_at
            FROM customers WHERE id=%s
            """,
            (customer_id,),
        )
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def add_customer(
    name: str,
    phone: str,
    email: str,
    id_proof: str,
    address: str,
) -> int:
    """Insert customer; return new id."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO customers (name, phone, email, id_proof, address)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (name.strip(), phone.strip(), email.strip() or None, id_proof.strip(), address.strip() or None),
        )
        conn.commit()
        return int(cur.lastrowid)
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def update_customer(
    customer_id: int,
    name: str,
    phone: str,
    email: str,
    id_proof: str,
    address: str,
) -> None:
    """Update customer fields."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE customers SET name=%s, phone=%s, email=%s, id_proof=%s, address=%s
            WHERE id=%s
            """,
            (
                name.strip(),
                phone.strip(),
                email.strip() or None,
                id_proof.strip(),
                address.strip() or None,
                customer_id,
            ),
        )
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def delete_customer(customer_id: int) -> None:
    """Delete customer if no booking history exists."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM bookings WHERE customer_id=%s LIMIT 1",
            (customer_id,),
        )
        if cur.fetchone():
            raise ValueError("Cannot delete customer with booking history.")
        cur.execute("DELETE FROM customers WHERE id=%s", (customer_id,))
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def search_customers(term: str) -> List[dict[str, Any]]:
    """Search by name, phone, email, or id_proof (LIKE)."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        like = f"%{term.strip()}%"
        cur.execute(
            """
            SELECT id, name, phone, email, id_proof, address, created_at
            FROM customers
            WHERE name LIKE %s OR phone LIKE %s OR email LIKE %s OR id_proof LIKE %s
            ORDER BY name
            """,
            (like, like, like, like),
        )
        return cur.fetchall() or []
    finally:
        cur.close()
        conn.close()


def count_customers_checked_in_today() -> int:
    """Distinct customers with active booking whose check_in is today."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(DISTINCT customer_id) FROM bookings
            WHERE status='active' AND check_in = CURDATE()
            """
        )
        row = cur.fetchone()
        return int(row[0]) if row else 0
    finally:
        cur.close()
        conn.close()
