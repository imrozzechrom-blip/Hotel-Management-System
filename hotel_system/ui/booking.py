"""
Check-in, check-out, and room assignment for active bookings.
"""

from __future__ import annotations

from datetime import date, datetime
import tkinter as tk
from tkinter import ttk
from typing import Any, Dict, List, Optional

from database import booking_queries, customer_queries, room_queries
from mysql.connector import Error as MySQLError

from ui.components import LabeledCombobox, LabeledEntry, SecondaryButton, StyledButton, TreeviewTable, show_error, show_info, show_warning


def _parse_date(s: str) -> date:
    return datetime.strptime(s.strip(), "%Y-%m-%d").date()


class BookingScreen(ttk.Frame):
    """Booking operations UI."""

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent)
        self._app = app
        self._customer_map: Dict[str, int] = {}
        self._room_map: Dict[str, int] = {}
        self._assign_room_map: Dict[str, int] = {}
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        ttk.Label(self, text="Booking", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        nb = ttk.Notebook(self)
        nb.grid(row=1, column=0, sticky="nsew")

        tab_in = ttk.Frame(nb, padding=10)
        tab_out = ttk.Frame(nb, padding=10)
        tab_asg = ttk.Frame(nb, padding=10)
        nb.add(tab_in, text="Check-in")
        nb.add(tab_out, text="Check-out")
        nb.add(tab_asg, text="Assign room")

        self._build_checkin(tab_in)
        self._build_checkout(tab_out)
        self._build_assign(tab_asg)

    def _build_checkin(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        self._ci_customer = LabeledCombobox(parent, "Customer", [], default="")
        self._ci_customer.grid(row=0, column=0, sticky="ew", pady=4)
        self._ci_room = LabeledCombobox(parent, "Room", [], default="")
        self._ci_room.grid(row=1, column=0, sticky="ew", pady=4)
        self._ci_date = LabeledEntry(parent, "Check-in (YYYY-MM-DD)")
        self._ci_date.grid(row=2, column=0, sticky="ew", pady=4)
        StyledButton(parent, text="Check-in", command=self._do_checkin, width=14).grid(
            row=3, column=0, pady=12
        )

    def _build_checkout(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        cols = (
            "booking_id",
            "customer",
            "room",
            "check_in",
            "rate",
        )
        self._co_table = TreeviewTable(
            parent,
            columns=cols,
            headings=("Booking", "Customer", "Room", "Check-in", "Rate/night"),
            height=8,
            column_widths={"booking_id": 60, "customer": 120, "room": 70, "check_in": 90, "rate": 70},
        )
        self._co_table.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        parent.rowconfigure(0, weight=1)
        self._co_date = LabeledEntry(parent, "Check-out (YYYY-MM-DD)")
        self._co_date.grid(row=1, column=0, sticky="ew", pady=4)
        StyledButton(parent, text="Check-out & bill", command=self._do_checkout, width=18).grid(
            row=2, column=0, pady=8
        )
        SecondaryButton(parent, text="Refresh active", command=self._refresh_active).grid(
            row=3, column=0
        )

    def _build_assign(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        cols = ("booking_id", "customer", "room", "check_in")
        self._as_table = TreeviewTable(
            parent,
            columns=cols,
            headings=("Booking", "Customer", "Current room", "Check-in"),
            height=7,
            column_widths={"booking_id": 60, "customer": 140, "room": 80, "check_in": 90},
        )
        self._as_table.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        parent.rowconfigure(0, weight=1)
        self._as_room = LabeledCombobox(parent, "New room", [], default="")
        self._as_room.grid(row=1, column=0, sticky="ew", pady=4)
        StyledButton(parent, text="Assign selected booking", command=self._do_assign, width=22).grid(
            row=2, column=0, pady=8
        )
        SecondaryButton(parent, text="Refresh", command=self._refresh_assign_tab).grid(row=3, column=0)

    def _reload_customer_combo(self) -> None:
        try:
            customers = customer_queries.list_customers()
        except MySQLError as e:
            show_error("Database", str(e))
            return
        labels: List[str] = []
        self._customer_map.clear()
        for c in customers:
            label = f"{c['id']}: {c['name']}"
            labels.append(label)
            self._customer_map[label] = int(c["id"])
        combo = self._ci_customer.combo
        combo["values"] = labels
        if labels:
            self._ci_customer.set(labels[0])
        else:
            self._ci_customer.set("")

    def _reload_room_combo(self) -> None:
        try:
            rooms = room_queries.list_available_rooms()
        except MySQLError as e:
            show_error("Database", str(e))
            return
        labels: List[str] = []
        self._room_map.clear()
        for r in rooms:
            label = f"{r['id']}: #{r['room_number']} ({r['room_type']}) ${r['price']}"
            labels.append(label)
            self._room_map[label] = int(r["id"])
        combo = self._ci_room.combo
        combo["values"] = labels
        if labels:
            self._ci_room.set(labels[0])
        else:
            self._ci_room.set("")

    def _reload_assign_rooms(self) -> None:
        try:
            rooms = room_queries.list_available_rooms()
        except MySQLError:
            return
        labels: List[str] = []
        self._assign_room_map.clear()
        for r in rooms:
            label = f"{r['id']}: #{r['room_number']} ({r['room_type']})"
            labels.append(label)
            self._assign_room_map[label] = int(r["id"])
        self._as_room.combo["values"] = labels
        if labels:
            self._as_room.set(labels[0])
        else:
            self._as_room.set("")

    def _refresh_active(self) -> None:
        try:
            active = booking_queries.list_active_bookings()
        except MySQLError as e:
            show_error("Database", str(e))
            return
        rows = [
            (
                b["booking_id"],
                b["customer_name"],
                b["room_number"],
                str(b["check_in"]),
                f"{float(b['rate_per_night']):.2f}",
            )
            for b in active
        ]
        self._co_table.insert_rows(rows, iid_prefix="a")
        rows2 = [
            (b["booking_id"], b["customer_name"], b["room_number"], str(b["check_in"]))
            for b in active
        ]
        self._as_table.insert_rows(rows2, iid_prefix="b")
        self._reload_assign_rooms()

    def _refresh_assign_tab(self) -> None:
        self._refresh_active()

    def _do_checkin(self) -> None:
        clabel = self._ci_customer.get()
        rlabel = self._ci_room.get()
        if not clabel or clabel not in self._customer_map:
            show_warning("Check-in", "Select a customer.")
            return
        if not rlabel or rlabel not in self._room_map:
            show_warning("Check-in", "Select an available room.")
            return
        try:
            d = _parse_date(self._ci_date.get() or date.today().isoformat())
        except ValueError:
            show_error("Check-in", "Invalid date. Use YYYY-MM-DD.")
            return
        cid = self._customer_map[clabel]
        rid = self._room_map[rlabel]
        try:
            booking_queries.check_in(cid, rid, d)
        except ValueError as e:
            show_warning("Check-in", str(e))
            return
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Check-in", "Guest checked in. Room marked booked.")
        self._ci_date.set(date.today().isoformat())
        self._reload_room_combo()
        self._refresh_active()

    def _do_checkout(self) -> None:
        vals = self._co_table.selected_values()
        if not vals:
            show_warning("Check-out", "Select an active booking in the table.")
            return
        try:
            bid = int(vals[0])
        except (TypeError, ValueError):
            return
        try:
            d = _parse_date(self._co_date.get() or date.today().isoformat())
        except ValueError:
            show_error("Check-out", "Invalid date. Use YYYY-MM-DD.")
            return
        try:
            summary = booking_queries.check_out(bid, d)
        except ValueError as e:
            show_warning("Check-out", str(e))
            return
        except MySQLError as e:
            show_error("Database", str(e))
            return
        msg = (
            f"Nights: {summary['nights']}\n"
            f"Rate/night: {summary['rate_per_night']:.2f}\n"
            f"Total: {summary['total_amount']:.2f}"
        )
        show_info("Check-out complete", msg)
        self._reload_room_combo()
        self._refresh_active()

    def _do_assign(self) -> None:
        vals = self._as_table.selected_values()
        if not vals:
            show_warning("Assign", "Select a booking.")
            return
        try:
            bid = int(vals[0])
        except (TypeError, ValueError):
            return
        rlabel = self._as_room.get()
        if not rlabel or rlabel not in self._assign_room_map:
            show_warning("Assign", "Select a target room.")
            return
        rid = self._assign_room_map[rlabel]
        try:
            booking_queries.assign_room_to_active_booking(bid, rid)
        except ValueError as e:
            show_warning("Assign", str(e))
            return
        except MySQLError as e:
            show_error("Database", str(e))
            return
        show_info("Assign", "Room updated for this booking.")
        self._reload_room_combo()
        self._reload_assign_rooms()
        self._refresh_active()

    def on_show(self) -> None:
        self._ci_date.set(date.today().isoformat())
        self._co_date.set(date.today().isoformat())
        self._reload_customer_combo()
        self._reload_room_combo()
        self._refresh_active()
