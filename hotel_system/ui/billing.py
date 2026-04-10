"""
Billing summary and optional PDF invoice export.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, ttk
from typing import Any, List, Optional

from database import booking_queries
from mysql.connector import Error as MySQLError

from ui.components import LabeledEntry, SecondaryButton, StyledButton, TreeviewTable, show_error, show_info, show_warning

try:
    from fpdf import FPDF
except ImportError:
    FPDF = None  # type: ignore[misc, assignment]


class BillingScreen(ttk.Frame):
    """View completed bookings and export invoices."""

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent)
        self._app = app
        self._current_booking_id: Optional[int] = None
        self._build()

    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        ttk.Label(self, text="Billing", font=("Segoe UI", 14, "bold")).grid(
            row=0, column=0, sticky="w", pady=(0, 8)
        )

        top = ttk.Frame(self)
        top.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self._bid = LabeledEntry(top, "Booking ID")
        self._bid.pack(side=tk.LEFT, fill=tk.X, expand=True)
        StyledButton(top, text="Load", command=self._load_by_id, width=8).pack(
            side=tk.LEFT, padx=(8, 0)
        )
        SecondaryButton(top, text="Refresh list", command=self.refresh, width=12).pack(
            side=tk.LEFT, padx=(6, 0)
        )

        cols = (
            "booking_id",
            "customer",
            "room",
            "check_in",
            "check_out",
            "nights",
            "total",
        )
        self._table = TreeviewTable(
            self,
            columns=cols,
            headings=("ID", "Customer", "Room", "In", "Out", "Nights", "Total"),
            height=10,
            column_widths={
                "booking_id": 44,
                "customer": 110,
                "room": 60,
                "check_in": 88,
                "check_out": 88,
                "nights": 50,
                "total": 70,
            },
        )
        self._table.grid(row=2, column=0, sticky="nsew")
        self._table.tree.bind("<<TreeviewSelect>>", self._on_select)

        summary = ttk.LabelFrame(self, text="Summary", padding=10)
        summary.grid(row=3, column=0, sticky="ew", pady=10)
        self._summary_text = tk.Text(summary, height=8, width=70, wrap="word", state="disabled")
        self._summary_text.pack(fill=tk.BOTH, expand=True)

        btns = ttk.Frame(self)
        btns.grid(row=4, column=0)
        StyledButton(btns, text="Export PDF", command=self._export_pdf, width=14).pack(
            side=tk.LEFT, padx=4
        )

    def _on_select(self, _evt: Any = None) -> None:
        vals = self._table.selected_values()
        if not vals:
            return
        try:
            self._current_booking_id = int(vals[0])
        except (TypeError, ValueError):
            self._current_booking_id = None
            return
        self._load_summary(self._current_booking_id)

    def _set_summary(self, text: str) -> None:
        self._summary_text.configure(state="normal")
        self._summary_text.delete("1.0", tk.END)
        self._summary_text.insert("1.0", text)
        self._summary_text.configure(state="disabled")

    def _load_by_id(self) -> None:
        raw = self._bid.get()
        if not raw:
            show_warning("Billing", "Enter a booking ID.")
            return
        try:
            bid = int(raw)
        except ValueError:
            show_error("Billing", "Booking ID must be a number.")
            return
        self._load_summary(bid)

    def _load_summary(self, booking_id: int) -> None:
        try:
            b = booking_queries.get_booking(booking_id)
        except MySQLError as e:
            show_error("Database", str(e))
            return
        if not b:
            self._set_summary("Booking not found.")
            return
        lines = [
            f"Booking #{b['booking_id']} — {b['status']}",
            f"Customer: {b['customer_name']}",
            f"Phone: {b.get('customer_phone') or '—'}",
            f"Email: {b.get('customer_email') or '—'}",
            f"ID proof: {b.get('id_proof') or '—'}",
            f"Address: {b.get('address') or '—'}",
            "",
            f"Room: #{b['room_number']} ({b['room_type']})",
            f"Check-in: {b['check_in']}",
            f"Check-out: {b.get('check_out') or '—'}",
            f"Nights: {b.get('nights') if b.get('nights') is not None else '—'}",
            f"Rate / night: {float(b['rate_per_night']):.2f}",
            f"Total amount: {float(b['total_amount']):.2f}" if b.get("total_amount") else "Total: pending / N/A",
        ]
        self._set_summary("\n".join(lines))
        self._current_booking_id = booking_id

    def refresh(self) -> None:
        try:
            rows_db = booking_queries.list_completed_bookings(300)
        except MySQLError as e:
            show_error("Database", str(e))
            return
        rows: List[tuple] = [
            (
                r["booking_id"],
                r["customer_name"],
                r["room_number"],
                str(r["check_in"]),
                str(r["check_out"]),
                r["nights"],
                f"{float(r['total_amount']):.2f}" if r.get("total_amount") else "",
            )
            for r in rows_db
        ]
        self._table.insert_rows(rows)

    def _export_pdf(self) -> None:
        if self._current_booking_id is None:
            show_warning("Billing", "Load or select a booking first.")
            return
        if FPDF is None:
            show_error("PDF", "Install fpdf2: pip install fpdf2")
            return
        try:
            b = booking_queries.get_booking(self._current_booking_id)
        except MySQLError as e:
            show_error("Database", str(e))
            return
        if not b:
            show_warning("Billing", "Booking not found.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF", "*.pdf")],
            title="Save invoice",
        )
        if not path:
            return
        try:
            self._write_invoice_pdf(path, b)
        except Exception as e:
            show_error("PDF", str(e))
            return
        show_info("Billing", f"Invoice saved to:\n{path}")

    def _write_invoice_pdf(self, path: str, b: Any) -> None:
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "Hotel Invoice", ln=True)
        pdf.set_font("Helvetica", size=11)
        pdf.ln(4)
        for line in [
            f"Booking ID: {b['booking_id']}",
            f"Customer: {b['customer_name']}",
            f"Room: {b['room_number']} ({b['room_type']})",
            f"Check-in: {b['check_in']}",
            f"Check-out: {b.get('check_out')}",
            f"Nights: {b.get('nights')}",
            f"Rate per night: {float(b['rate_per_night']):.2f}",
            f"Total: {float(b['total_amount']):.2f}" if b.get("total_amount") else "Total: N/A",
        ]:
            pdf.cell(0, 8, str(line), ln=True)
        pdf.output(path)

    def on_show(self) -> None:
        self.refresh()
