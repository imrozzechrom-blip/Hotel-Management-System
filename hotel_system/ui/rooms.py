"""
Room management: CRUD and Treeview list.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, List, Optional

from database import room_queries
from mysql.connector import Error as MySQLError

from ui.components import LabeledCombobox, LabeledEntry, SecondaryButton, StyledButton, TreeviewTable, show_error, show_info, show_warning

ROOM_TYPES = ("Single", "Double", "Deluxe", "Suite")
STATUSES = ("Available", "Booked")


class RoomsScreen(ttk.Frame):
    """Manage hotel rooms."""

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent)
        self._app = app
        self._selected_id: Optional[int] = None
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(top, text="Room management", font=("Segoe UI", 14, "bold")).pack(side=tk.LEFT)

        form = ttk.LabelFrame(self, text="Room details", padding=10)
        form.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(12, 0))
        form.columnconfigure(0, weight=1)

        self._num = LabeledEntry(form, "Room number")
        self._num.grid(row=0, column=0, sticky="ew", pady=4)
        self._rtype = LabeledCombobox(form, "Room type", ROOM_TYPES)
        self._rtype.grid(row=1, column=0, sticky="ew", pady=4)
        self._price = LabeledEntry(form, "Price")
        self._price.grid(row=2, column=0, sticky="ew", pady=4)
        self._status = LabeledCombobox(form, "Status", STATUSES)
        self._status.grid(row=3, column=0, sticky="ew", pady=4)

        btns = ttk.Frame(form)
        btns.grid(row=4, column=0, pady=12)
        StyledButton(btns, text="Add", command=self._add, width=10).pack(side=tk.LEFT, padx=2)
        StyledButton(btns, text="Update", command=self._update, width=10).pack(side=tk.LEFT, padx=2)
        SecondaryButton(btns, text="Delete", command=self._delete, width=10).pack(side=tk.LEFT, padx=2)
        SecondaryButton(btns, text="Clear", command=self._clear_form, width=10).pack(side=tk.LEFT, padx=2)

        list_fr = ttk.LabelFrame(self, text="All rooms", padding=8)
        list_fr.grid(row=1, column=0, sticky="nsew")
        list_fr.rowconfigure(0, weight=1)
        list_fr.columnconfigure(0, weight=1)

        cols = ("id", "room_number", "room_type", "price", "status")
        self._table = TreeviewTable(
            list_fr,
            columns=cols,
            headings=("ID", "Number", "Type", "Price", "Status"),
            height=14,
            column_widths={"id": 40, "room_number": 80, "room_type": 80, "price": 70, "status": 90},
        )
        self._table.grid(row=0, column=0, sticky="nsew")
        self._table.tree.bind("<<TreeviewSelect>>", self._on_select)

        SecondaryButton(list_fr, text="Refresh list", command=self.refresh).grid(row=1, column=0, pady=6)

    def _on_select(self, _evt: Any = None) -> None:
        vals = self._table.selected_values()
        if not vals:
            return
        try:
            self._selected_id = int(vals[0])
        except (TypeError, ValueError):
            self._selected_id = None
            return
        self._num.set(str(vals[1]))
        self._rtype.set(str(vals[2]))
        self._price.set(str(vals[3]))
        self._status.set(str(vals[4]))

    def _clear_form(self) -> None:
        self._selected_id = None
        self._num.set("")
        self._rtype.set(ROOM_TYPES[0])
        self._price.set("")
        self._status.set(STATUSES[0])
        self._table.tree.selection_remove(self._table.tree.selection())

    def _parse_price(self) -> float:
        raw = self._price.get().replace(",", ".")
        return float(raw)

    def _add(self) -> None:
        try:
            p = self._parse_price()
        except ValueError:
            show_error("Validation", "Price must be a number.")
            return
        try:
            room_queries.add_room(self._num.get(), self._rtype.get(), p, self._status.get())
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Rooms", "Room added.")
        self._clear_form()
        self.refresh()

    def _update(self) -> None:
        if self._selected_id is None:
            show_warning("Rooms", "Select a room in the table first.")
            return
        try:
            p = self._parse_price()
        except ValueError:
            show_error("Validation", "Price must be a number.")
            return
        try:
            room_queries.update_room(
                self._selected_id,
                self._num.get(),
                self._rtype.get(),
                p,
                self._status.get(),
            )
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Rooms", "Room updated.")
        self.refresh()

    def _delete(self) -> None:
        if self._selected_id is None:
            show_warning("Rooms", "Select a room to delete.")
            return
        try:
            room_queries.delete_room(self._selected_id)
        except ValueError as e:
            show_warning("Rooms", str(e))
            return
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Rooms", "Room deleted.")
        self._clear_form()
        self.refresh()

    def refresh(self) -> None:
        try:
            rows_db = room_queries.list_rooms()
        except MySQLError as e:
            show_error("Database", str(e))
            return
        rows: List[tuple] = [
            (r["id"], r["room_number"], r["room_type"], f"{r['price']:.2f}", r["status"])
            for r in rows_db
        ]
        self._table.insert_rows(rows)

    def on_show(self) -> None:
        self.refresh()
