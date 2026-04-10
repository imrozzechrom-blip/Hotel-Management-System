#!/usr/bin/env python3
"""
Hotel Management System — Tkinter + MySQL entry point.

Run from this directory with the same interpreter that has dependencies installed::

    python main.py

Avoid ``py main.py`` on Windows if a venv is active: the ``py`` launcher may use a
different Python than ``python`` inside the venv, which causes missing modules.
"""

from __future__ import annotations

import sys

try:
    import mysql.connector  # noqa: F401 — verify deps before loading database package
except ModuleNotFoundError:
    print(
        "Missing package 'mysql' (install mysql-connector-python) for this interpreter:\n"
        f"  {sys.executable}\n\n"
        "Fix:\n"
        "  1. Activate your venv, then run:  python -m pip install -r requirements.txt\n"
        "  2. Start the app with:            python main.py\n"
        "     (Use 'python', not 'py', so the venv's Python is used.)\n",
        file=sys.stderr,
    )
    sys.exit(1)

import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, Optional, Type

from mysql.connector import Error as MySQLError

from database.db import init_database

from ui.billing import BillingScreen
from ui.booking import BookingScreen
from ui.customers import CustomersScreen
from ui.dashboard import DashboardScreen
from ui.login import LoginScreen
from ui.rooms import RoomsScreen


class HotelApp:
    """Application shell: login, navigation, and lazy-loaded module views."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.user_id: Optional[int] = None
        self._content: Optional[ttk.Frame] = None
        self._current: Optional[ttk.Frame] = None
        self._views: Dict[str, ttk.Frame] = {}

        self.MODULES: Dict[str, Type[ttk.Frame]] = {
            "dashboard": DashboardScreen,
            "rooms": RoomsScreen,
            "customers": CustomersScreen,
            "booking": BookingScreen,
            "billing": BillingScreen,
        }

    def show_login(self) -> None:
        """Display the login screen full window."""
        self.user_id = None
        self._current = None
        self._views.clear()
        for w in self.root.winfo_children():
            w.destroy()
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        login = LoginScreen(self.root, self)
        login.grid(row=0, column=0, sticky="nsew")

    def on_login_success(self, user_id: int) -> None:
        """Switch from login to main navigation after successful auth."""
        self.user_id = user_id
        for w in self.root.winfo_children():
            w.destroy()
        self._build_main_shell()
        self.open_module("dashboard")

    def _build_main_shell(self) -> None:
        """Top navigation bar and content area."""
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        bar = ttk.Frame(self.root, padding=(10, 8))
        bar.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(0, weight=1)

        nav = ttk.Frame(bar)
        nav.grid(row=0, column=0, sticky="w")

        for label, key in [
            ("Dashboard", "dashboard"),
            ("Rooms", "rooms"),
            ("Customers", "customers"),
            ("Booking", "booking"),
            ("Billing", "billing"),
        ]:
            ttk.Button(nav, text=label, command=lambda k=key: self.open_module(k), width=12).pack(
                side=tk.LEFT, padx=2
            )

        ttk.Button(bar, text="Logout", command=self.logout, width=10).grid(
            row=0, column=1, sticky="e", padx=(12, 0)
        )

        self._content = ttk.Frame(self.root, padding=(12, 10))
        self._content.grid(row=1, column=0, sticky="nsew")
        self._content.columnconfigure(0, weight=1)
        self._content.rowconfigure(0, weight=1)

    def _get_view(self, name: str) -> ttk.Frame:
        assert self._content is not None
        if name not in self._views:
            cls = self.MODULES[name]
            frame: ttk.Frame = cls(self._content, self)
            self._views[name] = frame
        return self._views[name]

    def open_module(self, name: str) -> None:
        """Show a module inside the content area."""
        if name not in self.MODULES:
            return
        view = self._get_view(name)
        if self._current is not None and self._current is not view:
            self._current.grid_remove()
        on_show = getattr(view, "on_show", None)
        if callable(on_show):
            on_show()
        view.grid(row=0, column=0, sticky="nsew")
        self._current = view

    def logout(self) -> None:
        """Return to login and clear cached screens."""
        self._views.clear()
        self._content = None
        self._current = None
        self.show_login()


def _center_root(root: tk.Tk, width: int, height: int) -> None:
    root.update_idletasks()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    x = max((sw - width) // 2, 0)
    y = max((sh - height) // 2, 0)
    root.geometry(f"{width}x{height}+{x}+{y}")


def main() -> None:
    try:
        init_database()
    except MySQLError as e:
        print("MySQL error while initializing database:", e, file=sys.stderr)
        print(
            "Check MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE "
            "or edit database/db.py defaults.",
            file=sys.stderr,
        )
        sys.exit(1)
    except Exception as e:
        print("Failed to initialize database:", e, file=sys.stderr)
        sys.exit(1)

    root = tk.Tk()
    root.title("Hotel Management System")
    root.minsize(1000, 640)
    _center_root(root, 1100, 720)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TButton", padding=4)
    style.configure("TLabel", font=("Segoe UI", 10))
    style.configure("TFrame", background=style.lookup("TFrame", "background"))

    app = HotelApp(root)
    app.show_login()
    root.mainloop()


if __name__ == "__main__":
    main()
