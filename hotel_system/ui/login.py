"""
Login and optional password reset UI.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Optional

from database import db
from ui.components import LabeledEntry, SecondaryButton, StyledButton, center_toplevel, show_error, show_info, show_warning


class LoginScreen(ttk.Frame):
    """Username/password login validated against MySQL."""

    def __init__(self, parent: tk.Misc, app: Any) -> None:
        super().__init__(parent)
        self._app = app
        self._build()

    def _build(self) -> None:
        outer = ttk.Frame(self)
        outer.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(outer, text="Hotel Management", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 16)
        )
        ttk.Label(outer, text="Sign in", font=("Segoe UI", 11)).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )

        self._user = LabeledEntry(outer, "Username")
        self._user.grid(row=2, column=0, columnspan=2, sticky="ew", pady=4)
        self._pwd = LabeledEntry(outer, "Password", show="•")
        self._pwd.grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)

        btn_row = ttk.Frame(outer)
        btn_row.grid(row=4, column=0, columnspan=2, pady=16)
        StyledButton(btn_row, text="Login", command=self._on_login, width=12).pack(
            side=tk.LEFT, padx=4
        )
        SecondaryButton(btn_row, text="Forgot password", command=self._on_forgot, width=16).pack(
            side=tk.LEFT, padx=4
        )

        outer.columnconfigure(0, weight=1)

    def _on_login(self) -> None:
        u = self._user.get()
        p = self._pwd.get()
        try:
            uid = db.validate_login(u, p)
        except Exception as e:
            show_error("Database", str(e))
            return
        if uid is None:
            show_warning("Login", "Invalid username or password.")
            return
        self._app.on_login_success(uid)

    def _on_forgot(self) -> None:
        ForgotPasswordDialog(self.winfo_toplevel(), on_success=self._pwd.set)


class ForgotPasswordDialog(tk.Toplevel):
    """Reset password when username and registered email match."""

    def __init__(self, master: tk.Misc, on_success: Optional[Callable[[str], None]] = None) -> None:
        super().__init__(master)
        self.title("Reset password")
        self.resizable(False, False)
        center_toplevel(self, 380, 260)
        self._on_success = on_success

        f = ttk.Frame(self, padding=16)
        f.pack(fill=tk.BOTH, expand=True)
        ttk.Label(f, text="Enter your username and account email.").pack(anchor="w", pady=(0, 8))

        self._user = LabeledEntry(f, "Username")
        self._user.pack(fill=tk.X, pady=4)
        self._email = LabeledEntry(f, "Email")
        self._email.pack(fill=tk.X, pady=4)
        self._new = LabeledEntry(f, "New password", show="•")
        self._new.pack(fill=tk.X, pady=4)

        ttk.Frame(f, height=8).pack()
        StyledButton(f, text="Update password", command=self._save).pack(pady=4)

    def _save(self) -> None:
        try:
            ok = db.reset_password(self._user.get(), self._email.get(), self._new.get())
        except ValueError as e:
            show_error("Validation", str(e))
            return
        except Exception as e:
            show_error("Database", str(e))
            return
        if not ok:
            show_warning("Reset", "Username not found or email does not match.")
            return
        show_info("Reset", "Password updated. You can sign in now.")
        if self._on_success:
            self._on_success(self._new.get())
        self.destroy()
