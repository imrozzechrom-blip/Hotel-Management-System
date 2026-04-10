"""Database package for hotel management."""

from database.db import get_connection, init_database

__all__ = ["get_connection", "init_database"]
