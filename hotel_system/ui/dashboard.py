"""
Main dashboard with KPIs and navigation shortcuts.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any

from database import customer_queries, room_queries
from mysql.connector import Error as MySQLError

from ui.components import SecondaryButton, StyledButton, show_error


class DashboardScreen(ttk.Frame):
    """Displays summary stats and module launchers."""

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent)
        self._app = app
        self._stat_total = tk.StringVar(value="—")
        self._stat_booked = tk.StringVar(value="—")
        self._stat_avail = tk.StringVar(value="—")
        self._stat_today = tk.StringVar(value="—")
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        header = ttk.Frame(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        ttk.Label(header, text="Dashboard", font=("Segoe UI", 16, "bold")).pack(side=tk.LEFT)
        SecondaryButton(header, text="Refresh", command=self.refresh_stats, width=10).pack(
            side=tk.RIGHT
        )

        cards = ttk.Frame(self)
        cards.grid(row=1, column=0, sticky="ew", pady=8)
        for c in range(4):
            cards.columnconfigure(c, weight=1)

        self._card(cards, 0, "Total rooms", self._stat_total)
        self._card(cards, 1, "Booked", self._stat_booked)
        self._card(cards, 2, "Available", self._stat_avail)
        self._card(cards, 3, "Check-ins today", self._stat_today)

        nav = ttk.LabelFrame(self, text="Modules", padding=12)
        nav.grid(row=2, column=0, sticky="nsew", pady=16)
        self.rowconfigure(2, weight=1)
        nav.columnconfigure((0, 1), weight=1)

        buttons = [
            ("Rooms", lambda: self._app.open_module("rooms")),
            ("Customers", lambda: self._app.open_module("customers")),
            ("Booking", lambda: self._app.open_module("booking")),
            ("Billing", lambda: self._app.open_module("billing")),
        ]
        for i, (text, cmd) in enumerate(buttons):
            StyledButton(nav, text=text, command=cmd, width=18).grid(
                row=i // 2, column=i % 2, padx=8, pady=8, sticky="ew"
            )

    def _card(self, parent: tk.Misc, col: int, title: str, var: tk.StringVar) -> None:
        f = ttk.Frame(parent, relief="groove", padding=12)
        f.grid(row=0, column=col, padx=6, sticky="nsew")
        ttk.Label(f, text=title, font=("Segoe UI", 9)).pack(anchor="w")
        ttk.Label(f, textvariable=var, font=("Segoe UI", 20, "bold")).pack(anchor="w", pady=(4, 0))

    def refresh_stats(self) -> None:
        try:
            rc = room_queries.count_rooms_by_status()
            ct = customer_queries.count_customers_checked_in_today()
        except MySQLError as e:
            show_error("Database", str(e))
            return
        self._stat_total.set(str(rc["total"]))
        self._stat_booked.set(str(rc["booked"]))
        self._stat_avail.set(str(rc["available"]))
        self._stat_today.set(str(ct))

    def on_show(self) -> None:
        """Called when frame becomes visible."""
        self.refresh_stats()
