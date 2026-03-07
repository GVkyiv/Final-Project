from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from . import dialogs


class BirthdaysView(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkFrame, app) -> None:
        super().__init__(parent)
        self.app = app
        self.days_var = tk.StringVar(value="30")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_layout()
        self.apply_translations()

    def _build_layout(self) -> None:
        pad = self.app.ui_tokens.outer_pad
        gap = self.app.ui_tokens.section_gap

        self.controls = ctk.CTkFrame(self, corner_radius=self.app.ui_tokens.corner_radius)
        self.controls.grid(row=0, column=0, sticky="ew", padx=pad, pady=(pad, gap))

        self.days_label = ctk.CTkLabel(self.controls)
        self.days_label.grid(row=0, column=0, sticky="w", padx=(12, 6), pady=10)

        self.days_entry = ctk.CTkEntry(self.controls, textvariable=self.days_var, width=120)
        self.days_entry.grid(row=0, column=1, padx=(0, 8), pady=10)

        self.search_button = ctk.CTkButton(self.controls, width=96, command=self.refresh)
        self.search_button.grid(row=0, column=2, padx=(0, 12), pady=10)

        self.list_panel = ctk.CTkFrame(self, corner_radius=self.app.ui_tokens.corner_radius)
        self.list_panel.grid(row=1, column=0, sticky="nsew", padx=pad, pady=(0, pad))
        self.list_panel.grid_columnconfigure(0, weight=1)
        self.list_panel.grid_rowconfigure(1, weight=1)

        self.list_title = ctk.CTkLabel(self.list_panel, font=("Segoe UI Semibold", 16), anchor="w")
        self.list_title.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))

        self.list_scroll = ctk.CTkScrollableFrame(self.list_panel, corner_radius=self.app.ui_tokens.corner_radius)
        self.list_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.list_scroll.grid_columnconfigure(0, weight=1)

    def apply_translations(self) -> None:
        t = self.app.t
        self.days_label.configure(text=t("days_ahead"))
        self.search_button.configure(text=t("search"))
        self.list_title.configure(text=t("upcoming_birthdays"))

    def refresh(self) -> None:
        try:
            days = int(self.days_var.get().strip() or "0")
            rows = self.app.service.upcoming_birthdays(days)
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))
            return

        for widget in self.list_scroll.winfo_children():
            widget.destroy()

        if not rows:
            empty = ctk.CTkLabel(self.list_scroll, text=self.app.t("no_birthdays"), anchor="w")
            empty.grid(row=0, column=0, sticky="ew", padx=6, pady=6)
            return

        for idx, row in enumerate(rows):
            contact = row["contact"]
            button = ctk.CTkButton(
                self.list_scroll,
                text=(
                    f"{self.app.service.get_contact_display_name(contact)}\n"
                    f"{self.app.t('next_birthday')}: {row['next_birthday']} | {self.app.t('days_left')}: {row['days_left']}\n"
                    f"{self.app.service.get_contact_phone_display(contact) or '-'}"
                ),
                anchor="w",                height=72,
                corner_radius=self.app.ui_tokens.corner_radius,
                command=lambda cid=contact.id: self.app.open_contact(cid),
            )
            button.grid(row=idx, column=0, sticky="ew", padx=6, pady=4)

