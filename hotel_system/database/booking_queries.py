"""
Booking lifecycle: check-in, check-out, listings, billing data.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any, List, Optional

import mysql.connector
from mysql.connector import Error as MySQLError

from database.db import get_connection


def list_active_bookings() -> List[dict[str, Any]]:
    """Active bookings with customer and room details."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT b.id AS booking_id, b.customer_id, b.room_id, b.check_in, b.check_out,
                   b.nights, b.rate_per_night, b.total_amount, b.status,
                   c.name AS customer_name, c.phone AS customer_phone,
                   r.room_number, r.room_type
            FROM bookings b
            JOIN customers c ON c.id = b.customer_id
            JOIN rooms r ON r.id = b.room_id
            WHERE b.status = 'active'
            ORDER BY b.check_in DESC, b.id DESC
            """
        )
        return cur.fetchall() or []
    finally:
        cur.close()
        conn.close()


def list_completed_bookings(limit: int = 200) -> List[dict[str, Any]]:
    """Completed bookings for billing history."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT b.id AS booking_id, b.customer_id, b.room_id, b.check_in, b.check_out,
                   b.nights, b.rate_per_night, b.total_amount, b.status,
                   c.name AS customer_name, c.phone AS customer_phone,
                   r.room_number, r.room_type
            FROM bookings b
            JOIN customers c ON c.id = b.customer_id
            JOIN rooms r ON r.id = b.room_id
            WHERE b.status = 'completed'
            ORDER BY b.check_out DESC, b.id DESC
            LIMIT %s
            """,
            (limit,),
        )
        return cur.fetchall() or []
    finally:
        cur.close()
        conn.close()


def get_booking(booking_id: int) -> Optional[dict[str, Any]]:
    """Single booking with joins."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            """
            SELECT b.id AS booking_id, b.customer_id, b.room_id, b.check_in, b.check_out,
                   b.nights, b.rate_per_night, b.total_amount, b.status,
                   c.name AS customer_name, c.phone AS customer_phone, c.email AS customer_email,
                   c.id_proof, c.address,
                   r.room_number, r.room_type
            FROM bookings b
            JOIN customers c ON c.id = b.customer_id
            JOIN rooms r ON r.id = b.room_id
            WHERE b.id = %s
            """,
            (booking_id,),
        )
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()


def check_in(customer_id: int, room_id: int, check_in: date) -> int:
    """
    Create active booking and mark room Booked.
    Raises ValueError if room not available or already has active booking.
    """
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT status, price FROM rooms WHERE id=%s FOR UPDATE", (room_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError("Room not found.")
        if row["status"] != "Available":
            raise ValueError("Room is not available.")
        cur.execute(
            "SELECT id FROM bookings WHERE room_id=%s AND status='active'",
            (room_id,),
        )
        if cur.fetchone():
            raise ValueError("Room already has an active booking.")
        rate = float(row["price"])
        cur.execute(
            """
            INSERT INTO bookings (customer_id, room_id, check_in, rate_per_night, status)
            VALUES (%s, %s, %s, %s, 'active')
            """,
            (customer_id, room_id, check_in, rate),
        )
        booking_id = int(cur.lastrowid)
        cur.execute("UPDATE rooms SET status='Booked' WHERE id=%s", (room_id,))
        conn.commit()
        return booking_id
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def check_out(booking_id: int, check_out: date) -> dict[str, Any]:
    """
    Complete booking: set check_out, nights, total; free room.
    Returns summary dict for billing.
    """
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM bookings WHERE id=%s FOR UPDATE",
            (booking_id,),
        )
        b = cur.fetchone()
        if not b:
            raise ValueError("Booking not found.")
        if b["status"] != "active":
            raise ValueError("Booking is not active.")
        ci = b["check_in"]
        if hasattr(ci, "date"):
            ci = ci.date()
        if check_out < ci:
            raise ValueError("Check-out cannot be before check-in.")
        nights = (check_out - ci).days
        if nights < 1:
            nights = 1
        rate = Decimal(str(b["rate_per_night"]))
        total = rate * nights
        cur.execute(
            """
            UPDATE bookings SET check_out=%s, nights=%s, total_amount=%s, status='completed'
            WHERE id=%s
            """,
            (check_out, nights, float(total), booking_id),
        )
        room_id = b["room_id"]
        cur.execute("UPDATE rooms SET status='Available' WHERE id=%s", (room_id,))
        conn.commit()
        return {
            "booking_id": booking_id,
            "nights": nights,
            "rate_per_night": float(rate),
            "total_amount": float(total),
            "check_in": ci,
            "check_out": check_out,
            "room_id": room_id,
        }
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def assign_room_to_active_booking(booking_id: int, new_room_id: int) -> None:
    """
    Move active booking to another available room; update statuses.
    """
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(
            "SELECT room_id, status FROM bookings WHERE id=%s FOR UPDATE",
            (booking_id,),
        )
        b = cur.fetchone()
        if not b or b["status"] != "active":
            raise ValueError("Active booking not found.")
        old_room = b["room_id"]
        if old_room == new_room_id:
            return
        cur.execute("SELECT status, price FROM rooms WHERE id=%s FOR UPDATE", (new_room_id,))
        nr = cur.fetchone()
        if not nr or nr["status"] != "Available":
            raise ValueError("Target room is not available.")
        cur.execute(
            "SELECT id FROM bookings WHERE room_id=%s AND status='active' AND id <> %s",
            (new_room_id, booking_id),
        )
        if cur.fetchone():
            raise ValueError("Target room already assigned.")
        new_rate = float(nr["price"])
        cur.execute(
            "UPDATE bookings SET room_id=%s, rate_per_night=%s WHERE id=%s",
            (new_room_id, new_rate, booking_id),
        )
        cur.execute("UPDATE rooms SET status='Available' WHERE id=%s", (old_room,))
        cur.execute("UPDATE rooms SET status='Booked' WHERE id=%s", (new_room_id,))
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
