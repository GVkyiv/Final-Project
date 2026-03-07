from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from . import dialogs


class BirthdaysView(ttk.Frame):
    def __init__(self, parent: ttk.Frame, app) -> None:
        super().__init__(parent, padding=10)
        self.app = app
        self.days_var = tk.StringVar(value="30")
        self.visible_ids: dict[str, int] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.controls = ttk.Frame(self)
        self.controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        self.days_label = ttk.Label(self.controls)
        self.days_label.pack(side="left")
        self.days_entry = ttk.Entry(self.controls, textvariable=self.days_var, width=10)
        self.days_entry.pack(side="left", padx=6)
        self.search_button = ttk.Button(self.controls, command=self.refresh)
        self.search_button.pack(side="left", padx=4)

        self.tree = ttk.Treeview(
            self,
            columns=("first_name", "last_name", "phone", "email", "birthday", "days"),
            show="headings",
        )
        self.tree.grid(row=1, column=0, sticky="nsew")
        self.tree.bind("<Double-1>", self._open_contact)

        self.apply_translations()

    def apply_translations(self) -> None:
        t = self.app.t
        self.days_label.configure(text=t("days_ahead"))
        self.search_button.configure(text=t("search"))
        self.tree.heading("first_name", text=t("first_name"))
        self.tree.heading("last_name", text=t("last_name"))
        self.tree.heading("phone", text=t("phone"))
        self.tree.heading("email", text=t("email"))
        self.tree.heading("birthday", text=t("birthday"))
        self.tree.heading("days", text=t("days_left"))

    def refresh(self) -> None:
        try:
            days = int(self.days_var.get().strip() or "0")
            rows = self.app.service.upcoming_birthdays(days)
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))
            return

        self.visible_ids.clear()
        self.tree.delete(*self.tree.get_children())
        for row in rows:
            contact = row["contact"]
            iid = self.tree.insert(
                "",
                "end",
                values=(
                    contact.first_name,
                    contact.last_name,
                    self.app.service.get_contact_phone_display(contact),
                    contact.email or "",
                    row["next_birthday"],
                    row["days_left"],
                ),
            )
            self.visible_ids[iid] = contact.id

    def _open_contact(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        contact_id = self.visible_ids.get(selected[0])
        if contact_id is None:
            return
        self.app.open_contact(contact_id)
