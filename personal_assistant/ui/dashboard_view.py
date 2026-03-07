from __future__ import annotations

from pathlib import Path
import tkinter as tk
from tkinter import ttk

from . import dialogs


class DashboardView(ttk.Frame):
    def __init__(self, parent: ttk.Frame, app) -> None:
        super().__init__(parent, padding=10)
        self.app = app

        self.stats_vars = {
            "contacts_count": tk.StringVar(value="0"),
            "notes_count": tk.StringVar(value="0"),
            "favorite_contacts_count": tk.StringVar(value="0"),
            "pinned_notes_count": tk.StringVar(value="0"),
        }

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        self.quick_frame = ttk.LabelFrame(self, padding=10)
        self.quick_frame.grid(row=0, column=0, sticky="ew")
        self.quick_buttons = {
            "add_contact": ttk.Button(self.quick_frame, command=lambda: self.app.show_page("contacts")),
            "add_note": ttk.Button(self.quick_frame, command=lambda: self.app.show_page("notes")),
            "export_data": ttk.Button(self.quick_frame, command=self._export_data),
            "backup": ttk.Button(self.quick_frame, command=self._create_backup),
        }
        for idx, key in enumerate(["add_contact", "add_note", "export_data", "backup"]):
            self.quick_buttons[key].grid(row=0, column=idx, padx=4, pady=2, sticky="w")

        self.stats_frame = ttk.Frame(self)
        self.stats_frame.grid(row=1, column=0, sticky="ew", pady=(10, 10))

        self.stat_labels = {}
        for idx, key in enumerate(self.stats_vars):
            card = ttk.LabelFrame(self.stats_frame, padding=10)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            self.stats_frame.columnconfigure(idx, weight=1)
            title = ttk.Label(card)
            title.pack(anchor="w")
            value = ttk.Label(card, textvariable=self.stats_vars[key], font=("Segoe UI", 16, "bold"))
            value.pack(anchor="w", pady=(4, 0))
            self.stat_labels[key] = title

        self.bottom = ttk.Frame(self)
        self.bottom.grid(row=2, column=0, sticky="nsew")
        self.bottom.columnconfigure(0, weight=1)
        self.bottom.columnconfigure(1, weight=1)
        self.bottom.rowconfigure(0, weight=1)
        self.bottom.rowconfigure(1, weight=1)

        self.birthdays_frame = ttk.LabelFrame(self.bottom, padding=10)
        self.birthdays_frame.grid(row=0, column=0, columnspan=2, sticky="nsew", pady=(0, 8))
        self.birthdays_tree = ttk.Treeview(
            self.birthdays_frame,
            columns=("first_name", "last_name", "phone", "birthday", "days"),
            show="headings",
            height=8,
        )
        self.birthdays_tree.pack(fill="both", expand=True)
        self.birthdays_tree.bind("<Double-1>", self._open_birthday_contact)

        self.pinned_frame = ttk.LabelFrame(self.bottom, padding=10)
        self.pinned_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.pinned_tree = ttk.Treeview(self.pinned_frame, columns=("title", "updated"), show="headings", height=8)
        self.pinned_tree.pack(fill="both", expand=True)
        self.pinned_tree.bind("<Double-1>", self._open_pinned_note)

        self.recent_frame = ttk.LabelFrame(self.bottom, padding=10)
        self.recent_frame.grid(row=1, column=1, sticky="nsew")
        self.recent_tree = ttk.Treeview(self.recent_frame, columns=("type", "title", "updated"), show="headings", height=8)
        self.recent_tree.pack(fill="both", expand=True)
        self.recent_tree.bind("<Double-1>", self._open_recent_record)

        self.apply_translations()

    def apply_translations(self) -> None:
        t = self.app.t
        self.quick_frame.configure(text=t("quick_actions"))
        self.quick_buttons["add_contact"].configure(text=t("add_contact"))
        self.quick_buttons["add_note"].configure(text=t("add_note"))
        self.quick_buttons["export_data"].configure(text=t("export_data"))
        self.quick_buttons["backup"].configure(text=t("backup"))

        for key, label in self.stat_labels.items():
            label.configure(text=t(key))

        self.birthdays_frame.configure(text=t("upcoming_birthdays"))
        self.birthdays_tree.heading("first_name", text=t("first_name"))
        self.birthdays_tree.heading("last_name", text=t("last_name"))
        self.birthdays_tree.heading("phone", text=t("phone"))
        self.birthdays_tree.heading("birthday", text=t("next_birthday"))
        self.birthdays_tree.heading("days", text=t("days_left"))

        self.pinned_frame.configure(text=t("pinned_notes_count"))
        self.pinned_tree.heading("title", text=t("title"))
        self.pinned_tree.heading("updated", text=t("sort_updated"))

        self.recent_frame.configure(text=t("recent_records"))
        self.recent_tree.heading("type", text=t("filter"))
        self.recent_tree.heading("title", text=t("title"))
        self.recent_tree.heading("updated", text=t("sort_updated"))

    def refresh(self) -> None:
        data = self.app.service.dashboard_summary()
        for key in self.stats_vars:
            self.stats_vars[key].set(str(data[key]))

        self.birthdays_tree.delete(*self.birthdays_tree.get_children())
        for item in data["upcoming_birthdays"]:
            contact = item["contact"]
            self.birthdays_tree.insert(
                "",
                "end",
                values=(
                    contact.first_name,
                    contact.last_name,
                    self.app.service.get_contact_phone_display(contact),
                    item["next_birthday"],
                    item["days_left"],
                ),
                tags=(str(contact.id),),
            )

        self.pinned_tree.delete(*self.pinned_tree.get_children())
        for note in data["pinned_notes"]:
            self.pinned_tree.insert("", "end", values=(note.title, note.updated_at), tags=(str(note.id),))

        self.recent_tree.delete(*self.recent_tree.get_children())
        for item in data["recent_records"]:
            self.recent_tree.insert(
                "",
                "end",
                values=(item["type"], item["title"], item["updated_at"]),
                tags=(f"{item['type']}:{item['id']}",),
            )

    def _export_data(self) -> None:
        path = dialogs.ask_export_path(self.app.service.get_data_folder())
        if not path:
            return
        try:
            self.app.service.export_json(Path(path))
            dialogs.show_info(self.app.t("info"), self.app.t("export_done"))
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _create_backup(self) -> None:
        try:
            backup = self.app.service.create_backup()
            dialogs.show_info(self.app.t("info"), f"{self.app.t('backup_created')} {backup}")
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _open_birthday_contact(self, _event=None) -> None:
        selected = self.birthdays_tree.selection()
        if not selected:
            return
        tags = self.birthdays_tree.item(selected[0], "tags")
        if not tags:
            return
        self.app.open_contact(int(tags[0]))

    def _open_pinned_note(self, _event) -> None:
        selected = self.pinned_tree.selection()
        if not selected:
            return
        tags = self.pinned_tree.item(selected[0], "tags")
        if not tags:
            return
        self.app.open_note(int(tags[0]))

    def _open_recent_record(self, _event) -> None:
        selected = self.recent_tree.selection()
        if not selected:
            return
        tags = self.recent_tree.item(selected[0], "tags")
        if not tags:
            return
        payload = tags[0]
        kind, _, item_id = payload.partition(":")
        if kind == "contact":
            self.app.open_contact(int(item_id))
        elif kind == "note":
            self.app.open_note(int(item_id))
