"""
MySQL connection helpers and schema initialization.
"""

from __future__ import annotations

import hashlib
import os
from contextlib import contextmanager
from typing import Any, Generator, Optional

import mysql.connector
from mysql.connector import Error as MySQLError

# Default config; override with environment variables for production.
DB_CONFIG: dict[str, Any] = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "root"),
    "database": os.environ.get("MYSQL_DATABASE", "hotel_management"),
    "autocommit": False,
}


def hash_password(plain: str) -> str:
    """Return SHA-256 hex digest for storing passwords."""
    return hashlib.sha256(plain.encode("utf-8")).hexdigest()


def get_connection() -> mysql.connector.MySQLConnection:
    """Create a new database connection using DB_CONFIG."""
    return mysql.connector.connect(**DB_CONFIG)


@contextmanager
def get_cursor(
    dictionary: bool = True,
) -> Generator[Any, None, None]:
    """
    Yield a cursor inside a transaction; commit on success, rollback on error.
    """
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=dictionary)
        yield cur
        conn.commit()
    except MySQLError:
        conn.rollback()
        raise
    finally:
        try:
            cur.close()
        except Exception:
            pass
        conn.close()


def init_database() -> None:
    """
    Create database and tables if they do not exist.
    Inserts default admin user (username: admin, password: admin123) if none exist.
    """
    config = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    config["autocommit"] = True
    conn = mysql.connector.connect(**config)
    try:
        cur = conn.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        cur.execute(f"USE `{DB_CONFIG['database']}`")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(64) NOT NULL UNIQUE,
                password_hash VARCHAR(128) NOT NULL,
                email VARCHAR(255) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS rooms (
                id INT AUTO_INCREMENT PRIMARY KEY,
                room_number VARCHAR(32) NOT NULL UNIQUE,
                room_type ENUM('Single','Double','Deluxe','Suite') NOT NULL,
                price DECIMAL(10,2) NOT NULL DEFAULT 0,
                status ENUM('Available','Booked') NOT NULL DEFAULT 'Available'
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                phone VARCHAR(32) NOT NULL,
                email VARCHAR(255) NULL,
                id_proof VARCHAR(128) NOT NULL,
                address TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                customer_id INT NOT NULL,
                room_id INT NOT NULL,
                check_in DATE NOT NULL,
                check_out DATE NULL,
                nights INT NULL,
                rate_per_night DECIMAL(10,2) NOT NULL,
                total_amount DECIMAL(10,2) NULL,
                status ENUM('active','completed') NOT NULL DEFAULT 'active',
                FOREIGN KEY (customer_id) REFERENCES customers(id)
                    ON DELETE RESTRICT ON UPDATE CASCADE,
                FOREIGN KEY (room_id) REFERENCES rooms(id)
                    ON DELETE RESTRICT ON UPDATE CASCADE
            )
            """
        )
        cur.execute("SELECT COUNT(*) FROM users")
        (count,) = cur.fetchone()
        if count == 0:
            cur.execute(
                "INSERT INTO users (username, password_hash, email) VALUES (%s, %s, %s)",
                ("admin", hash_password("admin123"), "admin@hotel.local"),
            )
        conn.commit()
    finally:
        cur.close()
        conn.close()


def validate_login(username: str, password: str) -> Optional[int]:
    """
    Return user id if credentials match, else None.
    """
    if not username or not password:
        return None
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, password_hash FROM users WHERE username=%s",
            (username.strip(),),
        )
        row = cur.fetchone()
        if not row:
            return None
        user_id, stored = row
        if hash_password(password) == stored:
            return int(user_id)
        return None
    finally:
        cur.close()
        conn.close()


def reset_password(username: str, email: str, new_password: str) -> bool:
    """
    If username and email match a row, update password. Return True on success.
    """
    if not new_password or len(new_password) < 4:
        raise ValueError("New password must be at least 4 characters.")
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, email FROM users WHERE username=%s",
            (username.strip(),),
        )
        row = cur.fetchone()
        if not row:
            return False
        db_email = row[1] or ""
        if db_email.lower() != email.strip().lower():
            return False
        cur.execute(
            "UPDATE users SET password_hash=%s WHERE id=%s",
            (hash_password(new_password), row[0]),
        )
        conn.commit()
        return True
    except MySQLError:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()
