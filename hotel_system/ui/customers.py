"""
Customer management: CRUD, search, and list.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, List, Optional

from database import customer_queries
from mysql.connector import Error as MySQLError

from ui.components import LabeledEntry, SecondaryButton, StyledButton, TreeviewTable, show_error, show_info, show_warning


class CustomersScreen(ttk.Frame):
    """Manage guests."""

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent)
        self._app = app
        self._selected_id: Optional[int] = None
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        ttk.Label(self, text="Customer management", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8)
        )

        search_fr = ttk.Frame(self)
        search_fr.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self._search = LabeledEntry(search_fr, "Search")
        self._search.pack(side=tk.LEFT, fill=tk.X, expand=True)
        StyledButton(search_fr, text="Search", command=self._do_search, width=10).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        SecondaryButton(search_fr, text="Show all", command=self.refresh, width=10).pack(
            side=tk.LEFT, padx=(4, 0)
        )

        list_fr = ttk.LabelFrame(self, text="Customers", padding=8)
        list_fr.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
        list_fr.rowconfigure(0, weight=1)
        list_fr.columnconfigure(0, weight=1)

        cols = ("id", "name", "phone", "email", "id_proof", "address")
        self._table = TreeviewTable(
            list_fr,
            columns=cols,
            headings=("ID", "Name", "Phone", "Email", "ID proof", "Address"),
            height=12,
            column_widths={
                "id": 36,
                "name": 100,
                "phone": 90,
                "email": 120,
                "id_proof": 80,
                "address": 140,
            },
        )
        self._table.grid(row=0, column=0, sticky="nsew")
        self._table.tree.bind("<<TreeviewSelect>>", self._on_select)

        form = ttk.LabelFrame(self, text="Details", padding=10)
        form.grid(row=2, column=1, sticky="nsew")
        self._name = LabeledEntry(form, "Name")
        self._name.grid(row=0, column=0, sticky="ew", pady=4)
        self._phone = LabeledEntry(form, "Phone")
        self._phone.grid(row=1, column=0, sticky="ew", pady=4)
        self._email = LabeledEntry(form, "Email")
        self._email.grid(row=2, column=0, sticky="ew", pady=4)
        self._proof = LabeledEntry(form, "ID proof")
        self._proof.grid(row=3, column=0, sticky="ew", pady=4)
        self._addr = LabeledEntry(form, "Address")
        self._addr.grid(row=4, column=0, sticky="ew", pady=4)

        btns = ttk.Frame(form)
        btns.grid(row=5, column=0, pady=12)
        StyledButton(btns, text="Add", command=self._add, width=9).pack(side=tk.LEFT, padx=2)
        StyledButton(btns, text="Update", command=self._update, width=9).pack(side=tk.LEFT, padx=2)
        SecondaryButton(btns, text="Delete", command=self._delete, width=9).pack(side=tk.LEFT, padx=2)
        SecondaryButton(btns, text="Clear", command=self._clear_form, width=9).pack(side=tk.LEFT, padx=2)

    def _on_select(self, _evt: Any = None) -> None:
        vals = self._table.selected_values()
        if not vals:
            return
        try:
            self._selected_id = int(vals[0])
        except (TypeError, ValueError):
            self._selected_id = None
            return
        self._name.set(str(vals[1]))
        self._phone.set(str(vals[2]))
        self._email.set(str(vals[3]) if vals[3] else "")
        self._proof.set(str(vals[4]))
        self._addr.set(str(vals[5]) if vals[5] else "")

    def _clear_form(self) -> None:
        self._selected_id = None
        for w in (self._name, self._phone, self._email, self._proof, self._addr):
            w.set("")
        self._table.tree.selection_remove(self._table.tree.selection())

    def _add(self) -> None:
        if not self._name.get() or not self._phone.get() or not self._proof.get():
            show_warning("Customers", "Name, phone, and ID proof are required.")
            return
        try:
            customer_queries.add_customer(
                self._name.get(),
                self._phone.get(),
                self._email.get(),
                self._proof.get(),
                self._addr.get(),
            )
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Customers", "Customer added.")
        self._clear_form()
        self.refresh()

    def _update(self) -> None:
        if self._selected_id is None:
            show_warning("Customers", "Select a customer first.")
            return
        if not self._name.get() or not self._phone.get() or not self._proof.get():
            show_warning("Customers", "Name, phone, and ID proof are required.")
            return
        try:
            customer_queries.update_customer(
                self._selected_id,
                self._name.get(),
                self._phone.get(),
                self._email.get(),
                self._proof.get(),
                self._addr.get(),
            )
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Customers", "Customer updated.")
        self.refresh()

    def _delete(self) -> None:
        if self._selected_id is None:
            show_warning("Customers", "Select a customer to delete.")
            return
        try:
            customer_queries.delete_customer(self._selected_id)
        except ValueError as e:
            show_warning("Customers", str(e))
            return
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Customers", "Customer deleted.")
        self._clear_form()
        self.refresh()

    def _do_search(self) -> None:
        term = self._search.get()
        if not term:
            self.refresh()
            return
        try:
            rows_db = customer_queries.search_customers(term)
        except MySQLError as e:
            show_error("Database", str(e))
            return
        self._load_rows(rows_db)

    def _load_rows(self, rows_db: List[Any]) -> None:
        rows = [
            (
                r["id"],
                r["name"],
                r["phone"],
                r.get("email") or "",
                r["id_proof"],
                (r.get("address") or "")[:80],
            )
            for r in rows_db
        ]
        self._table.insert_rows(rows)

    def refresh(self) -> None:
        try:
            rows_db = customer_queries.list_customers()
        except MySQLError as e:
            show_error("Database", str(e))
            return
        self._load_rows(rows_db)

    def on_show(self) -> None:
        self.refresh()
