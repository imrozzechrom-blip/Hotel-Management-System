"""
CRUD and listing operations for rooms.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any, List, Optional

import mysql.connector
from mysql.connector import Error as MySQLError

from database.db import get_connection


def list_rooms() -> List[dict[str, Any]]:
    """Return all rooms ordered by room number."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT id, room_number, room_type, price, status FROM rooms ORDER BY room_number"
        )
        rows = cur.fetchall()
        return rows or []
    except MySQLError:
        raise
    finally:
        cur.close()
        conn.close()


def get_room(room_id: int) -> Optional[dict[str, Any]]:
    """Return one room by id or None."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT id, room_number, room_type, price, status FROM rooms WHERE id = %s",
            (room_id,),
        )
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def add_room(
    room_number: str,
    room_type: str,
    price: Decimal | float,
    status: str = "Available",
) -> int:
    """Insert a room; return new id."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO rooms (room_number, room_type, price, status)
            VALUES (%s, %s, %s, %s)
            """,
            (room_number.strip(), room_type, float(price), status),
        )
        conn.commit()
        return int(cur.lastrowid)
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def update_room(
    room_id: int,
    room_number: str,
    room_type: str,
    price: Decimal | float,
    status: str,
) -> None:
    """Update an existing room."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE rooms SET room_number=%s, room_type=%s, price=%s, status=%s
            WHERE id=%s
            """,
            (room_number.strip(), room_type, float(price), status, room_id),
        )
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def delete_room(room_id: int) -> None:
    """Delete a room if no booking history references it."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM bookings WHERE room_id=%s LIMIT 1", (room_id,))
        if cur.fetchone():
            raise ValueError("Cannot delete room that appears in bookings.")
        cur.execute("DELETE FROM rooms WHERE id=%s", (room_id,))
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def set_room_status(room_id: int, status: str) -> None:
    """Set room status to Available or Booked."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE rooms SET status=%s WHERE id=%s", (status, room_id))
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def count_rooms_by_status() -> dict[str, int]:
    """Return counts: total, booked, available."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM rooms")
        total = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM rooms WHERE status='Booked'")
        booked = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM rooms WHERE status='Available'")
        available = cur.fetchone()[0]
        return {"total": int(total), "booked": int(booked), "available": int(available)}
    finally:
        cur.close()
        conn.close()


def list_available_rooms() -> List[dict[str, Any]]:
    """Rooms with status Available."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT id, room_number, room_type, price, status
            FROM rooms WHERE status='Available' ORDER BY room_number
            """
        )
        return cur.fetchall() or []
    finally:
        cur.close()
        conn.close()
