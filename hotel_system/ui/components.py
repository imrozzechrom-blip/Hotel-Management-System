"""
Reusable Tkinter/ttk widgets: buttons, labeled inputs, tree tables.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Iterable, List, Optional, Sequence, Tuple


class StyledButton(ttk.Button):
    """Primary-styled ttk button with consistent padding."""

    def __init__(
        self,
        master: tk.Misc,
        text: str = "",
        command: Optional[Callable[[], None]] = None,
        *,
        width: Optional[int] = None,
        style: str = "TButton",
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            text=text,
            command=command,
            style=style,
            width=width,
            **kwargs,
        )


class SecondaryButton(ttk.Button):
    """Secondary action button."""

    def __init__(
        self,
        master: tk.Misc,
        text: str = "",
        command: Optional[Callable[[], None]] = None,
        *,
        width: Optional[int] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(master, text=text, command=command, width=width, **kwargs)


class LabeledEntry(ttk.Frame):
    """Label + Entry row for forms."""

    def __init__(
        self,
        master: tk.Misc,
        label: str,
        *,
        width: int = 28,
        show: str = "",
        default: str = "",
    ) -> None:
        super().__init__(master)
        self._var = tk.StringVar(value=default)
        ttk.Label(self, text=label, width=14, anchor="e").pack(side=tk.LEFT, padx=(0, 8))
        self.entry = ttk.Entry(self, textvariable=self._var, width=width, show=show)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def get(self) -> str:
        return self._var.get().strip()

    def set(self, value: str) -> None:
        self._var.set(value)

    def focus_set(self) -> None:  # type: ignore[override]
        self.entry.focus_set()


class LabeledCombobox(ttk.Frame):
    """Label + read-only combobox."""

    def __init__(
        self,
        master: tk.Misc,
        label: str,
        values: Sequence[str],
        *,
        width: int = 26,
        default: str = "",
    ) -> None:
        super().__init__(master)
        self._var = tk.StringVar(value=default or (values[0] if values else ""))
        ttk.Label(self, text=label, width=14, anchor="e").pack(side=tk.LEFT, padx=(0, 8))
        self.combo = ttk.Combobox(
            self,
            textvariable=self._var,
            values=list(values),
            state="readonly",
            width=width,
        )
        self.combo.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def get(self) -> str:
        return self._var.get().strip()

    def set(self, value: str) -> None:
        self._var.set(value)


class TreeviewTable(ttk.Frame):
    """
    Scrollable Treeview with configured columns; helper to load rows.
    """

    def __init__(
        self,
        master: tk.Misc,
        columns: Tuple[str, ...],
        headings: Optional[Iterable[str]] = None,
        *,
        height: int = 12,
        column_widths: Optional[dict[str, int]] = None,
    ) -> None:
        super().__init__(master)
        hs = ttk.Scrollbar(self, orient=tk.HORIZONTAL)
        vs = ttk.Scrollbar(self, orient=tk.VERTICAL)
        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            height=height,
            xscrollcommand=hs.set,
            yscrollcommand=vs.set,
            selectmode="browse",
        )
        hs.config(command=self.tree.xview)
        vs.config(command=self.tree.yview)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        widths = column_widths or {}
        heads = list(headings) if headings is not None else list(columns)
        for i, col in enumerate(columns):
            self.tree.heading(col, text=heads[i] if i < len(heads) else col)
            self.tree.column(col, width=widths.get(col, 100), anchor="w")

    def clear(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

    def insert_rows(self, rows: Iterable[Sequence[Any]], iid_prefix: str = "r") -> None:
        self.clear()
        for idx, row in enumerate(rows):
            self.tree.insert("", tk.END, iid=f"{iid_prefix}{idx}", values=tuple(row))

    def selected_iid(self) -> Optional[str]:
        sel = self.tree.selection()
        return sel[0] if sel else None

    def selected_values(self) -> Optional[Tuple[Any, ...]]:
        iid = self.selected_iid()
        if not iid:
            return None
        return self.tree.item(iid, "values")


def center_toplevel(win: tk.Toplevel, width: int, height: int) -> None:
    """Center a toplevel on screen."""
    win.update_idletasks()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = max((sw - width) // 2, 0)
    y = max((sh - height) // 2, 0)
    win.geometry(f"{width}x{height}+{x}+{y}")


def show_error(title: str, message: str) -> None:
    messagebox.showerror(title, message)


def show_info(title: str, message: str) -> None:
    messagebox.showinfo(title, message)


def show_warning(title: str, message: str) -> None:
    messagebox.showwarning(title, message)
