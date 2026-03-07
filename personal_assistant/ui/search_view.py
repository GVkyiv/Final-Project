from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class SearchView(ttk.Frame):
    def __init__(self, parent: ttk.Frame, app) -> None:
        super().__init__(parent, padding=10)
        self.app = app
        self.query_var = tk.StringVar()

        self.contact_ids: dict[str, int] = {}
        self.note_ids: dict[str, int] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.controls = ttk.Frame(self)
        self.controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.controls.columnconfigure(1, weight=1)

        self.query_label = ttk.Label(self.controls)
        self.query_label.grid(row=0, column=0, sticky="w")
        self.query_entry = ttk.Entry(self.controls, textvariable=self.query_var)
        self.query_entry.grid(row=0, column=1, sticky="ew", padx=8)
        self.search_button = ttk.Button(self.controls, command=self._search)
        self.search_button.grid(row=0, column=2, padx=4)

        self.bottom = ttk.Frame(self)
        self.bottom.grid(row=1, column=0, sticky="nsew")
        self.bottom.columnconfigure(0, weight=1)
        self.bottom.columnconfigure(1, weight=1)
        self.bottom.rowconfigure(0, weight=1)

        self.contacts_frame = ttk.LabelFrame(self.bottom, padding=10)
        self.contacts_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.contacts_tree = ttk.Treeview(
            self.contacts_frame,
            columns=("first_name", "nickname", "last_name", "phone", "email", "country"),
            show="headings",
        )
        self.contacts_tree.pack(fill="both", expand=True)
        self.contacts_tree.bind("<Double-1>", self._open_contact)

        self.notes_frame = ttk.LabelFrame(self.bottom, padding=10)
        self.notes_frame.grid(row=0, column=1, sticky="nsew")
        self.notes_tree = ttk.Treeview(self.notes_frame, columns=("title", "tags", "updated"), show="headings")
        self.notes_tree.pack(fill="both", expand=True)
        self.notes_tree.bind("<Double-1>", self._open_note)

        self.apply_translations()

    def apply_translations(self) -> None:
        t = self.app.t
        self.query_label.configure(text=t("query"))
        self.search_button.configure(text=t("search"))

        self.contacts_frame.configure(text=t("contacts_results"))
        self.contacts_tree.heading("first_name", text=t("first_name"))
        self.contacts_tree.heading("nickname", text=t("nickname"))
        self.contacts_tree.heading("last_name", text=t("last_name"))
        self.contacts_tree.heading("phone", text=t("phone"))
        self.contacts_tree.heading("email", text=t("email"))
        self.contacts_tree.heading("country", text=t("country"))

        self.notes_frame.configure(text=t("notes_results"))
        self.notes_tree.heading("title", text=t("title"))
        self.notes_tree.heading("tags", text=t("tags"))
        self.notes_tree.heading("updated", text=t("sort_updated"))

    def refresh(self) -> None:
        # keep existing query and results when changing pages/language
        pass

    def run_search(self, query: str) -> None:
        self.query_var.set(query)
        self._search()

    def _search(self) -> None:
        query = self.query_var.get().strip()
        if not query:
            self.contacts_tree.delete(*self.contacts_tree.get_children())
            self.notes_tree.delete(*self.notes_tree.get_children())
            return

        result = self.app.service.global_search(query)

        self.contact_ids.clear()
        self.contacts_tree.delete(*self.contacts_tree.get_children())
        for contact in result["contacts"]:
            iid = self.contacts_tree.insert(
                "",
                "end",
                values=(
                    contact.first_name,
                    contact.nickname,
                    contact.last_name,
                    self.app.service.get_contact_phone_display(contact),
                    contact.email or "",
                    self.app.service.country_to_display(contact.country, self.app.i18n.language),
                ),
            )
            self.contact_ids[iid] = contact.id

        self.note_ids.clear()
        self.notes_tree.delete(*self.notes_tree.get_children())
        for note in result["notes"]:
            iid = self.notes_tree.insert("", "end", values=(note.title, ", ".join(note.tags), note.updated_at))
            self.note_ids[iid] = note.id

    def _open_contact(self, _event=None) -> None:
        selected = self.contacts_tree.selection()
        if not selected:
            return
        contact_id = self.contact_ids.get(selected[0])
        if contact_id is None:
            return
        self.app.open_contact(contact_id)

    def _open_note(self, _event=None) -> None:
        selected = self.notes_tree.selection()
        if not selected:
            return
        note_id = self.note_ids.get(selected[0])
        if note_id is None:
            return
        self.app.open_note(note_id)

