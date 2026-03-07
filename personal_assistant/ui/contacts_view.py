from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from personal_assistant.app.utils import split_csv
from . import dialogs


class ContactsView(ttk.Frame):
    def __init__(self, parent: ttk.Frame, app) -> None:
        super().__init__(parent, padding=10)
        self.app = app
        self.selected_contact_id: int | None = None
        self.visible_ids: dict[str, int] = {}

        self.query_var = tk.StringVar()
        self.filter_var = tk.StringVar()
        self.sort_var = tk.StringVar()

        self.name_var = tk.StringVar()
        self.phones_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.birthday_var = tk.StringVar()
        self.favorite_var = tk.BooleanVar(value=False)

        self.filter_value = "all"
        self.sort_value = "name"
        self._filter_map: dict[str, str] = {}
        self._sort_map: dict[str, str] = {}

        self.columnconfigure(0, weight=2)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        self.top_controls = ttk.Frame(self)
        self.top_controls.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        for idx in range(8):
            self.top_controls.columnconfigure(idx, weight=1 if idx in {1, 5} else 0)

        self.query_label = ttk.Label(self.top_controls)
        self.query_label.grid(row=0, column=0, sticky="w")
        self.query_entry = ttk.Entry(self.top_controls, textvariable=self.query_var)
        self.query_entry.grid(row=0, column=1, sticky="ew", padx=(4, 8))

        self.filter_label = ttk.Label(self.top_controls)
        self.filter_label.grid(row=0, column=2, sticky="w")
        self.filter_combo = ttk.Combobox(self.top_controls, textvariable=self.filter_var, state="readonly", width=18)
        self.filter_combo.grid(row=0, column=3, sticky="w", padx=(4, 8))
        self.filter_combo.bind("<<ComboboxSelected>>", lambda _event: self._on_filter_changed())

        self.sort_label = ttk.Label(self.top_controls)
        self.sort_label.grid(row=0, column=4, sticky="w")
        self.sort_combo = ttk.Combobox(self.top_controls, textvariable=self.sort_var, state="readonly", width=18)
        self.sort_combo.grid(row=0, column=5, sticky="w", padx=(4, 8))
        self.sort_combo.bind("<<ComboboxSelected>>", lambda _event: self._on_sort_changed())

        self.search_button = ttk.Button(self.top_controls, command=self.refresh)
        self.search_button.grid(row=0, column=6, padx=4)
        self.reset_button = ttk.Button(self.top_controls, command=self._reset_filters)
        self.reset_button.grid(row=0, column=7, padx=4)

        self.tree = ttk.Treeview(
            self,
            columns=("name", "phones", "email", "birthday", "favorite"),
            show="headings",
            selectmode="browse",
        )
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.form = ttk.LabelFrame(self, padding=10)
        self.form.grid(row=1, column=1, sticky="nsew")
        self.form.columnconfigure(1, weight=1)
        self.form.rowconfigure(6, weight=1)

        self.name_label = ttk.Label(self.form)
        self.name_label.grid(row=0, column=0, sticky="w", pady=3)
        self.name_entry = ttk.Entry(self.form, textvariable=self.name_var)
        self.name_entry.grid(row=0, column=1, sticky="ew", pady=3)

        self.phones_label = ttk.Label(self.form)
        self.phones_label.grid(row=1, column=0, sticky="w", pady=3)
        self.phones_entry = ttk.Entry(self.form, textvariable=self.phones_var)
        self.phones_entry.grid(row=1, column=1, sticky="ew", pady=3)

        self.email_label = ttk.Label(self.form)
        self.email_label.grid(row=2, column=0, sticky="w", pady=3)
        self.email_entry = ttk.Entry(self.form, textvariable=self.email_var)
        self.email_entry.grid(row=2, column=1, sticky="ew", pady=3)

        self.address_label = ttk.Label(self.form)
        self.address_label.grid(row=3, column=0, sticky="w", pady=3)
        self.address_entry = ttk.Entry(self.form, textvariable=self.address_var)
        self.address_entry.grid(row=3, column=1, sticky="ew", pady=3)

        self.birthday_label = ttk.Label(self.form)
        self.birthday_label.grid(row=4, column=0, sticky="w", pady=3)
        self.birthday_entry = ttk.Entry(self.form, textvariable=self.birthday_var)
        self.birthday_entry.grid(row=4, column=1, sticky="ew", pady=3)

        self.favorite_check = ttk.Checkbutton(self.form, variable=self.favorite_var)
        self.favorite_check.grid(row=5, column=1, sticky="w", pady=3)

        self.comment_label = ttk.Label(self.form)
        self.comment_label.grid(row=6, column=0, sticky="nw", pady=3)
        self.comment_text = tk.Text(self.form, height=5, wrap="word")
        self.comment_text.grid(row=6, column=1, sticky="nsew", pady=3)

        self.button_row = ttk.Frame(self.form)
        self.button_row.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        self.add_button = ttk.Button(self.button_row, command=self.add_contact)
        self.add_button.grid(row=0, column=0, padx=2, pady=2)
        self.update_button = ttk.Button(self.button_row, command=self.update_contact)
        self.update_button.grid(row=0, column=1, padx=2, pady=2)
        self.delete_button = ttk.Button(self.button_row, command=self.delete_contact)
        self.delete_button.grid(row=0, column=2, padx=2, pady=2)
        self.copy_phone_button = ttk.Button(self.button_row, command=self.copy_phone)
        self.copy_phone_button.grid(row=1, column=0, padx=2, pady=2)
        self.copy_email_button = ttk.Button(self.button_row, command=self.copy_email)
        self.copy_email_button.grid(row=1, column=1, padx=2, pady=2)
        self.toggle_favorite_button = ttk.Button(self.button_row, command=self.toggle_favorite)
        self.toggle_favorite_button.grid(row=1, column=2, padx=2, pady=2)
        self.clear_button = ttk.Button(self.button_row, command=self.clear_form)
        self.clear_button.grid(row=2, column=0, padx=2, pady=2)

        self.apply_translations()

    def apply_translations(self) -> None:
        t = self.app.t
        self.query_label.configure(text=t("query"))
        self.filter_label.configure(text=t("filter"))
        self.sort_label.configure(text=t("sort"))
        self.search_button.configure(text=t("search"))
        self.reset_button.configure(text=t("reset"))

        self.tree.heading("name", text=t("name"))
        self.tree.heading("phones", text=t("phones"))
        self.tree.heading("email", text=t("email"))
        self.tree.heading("birthday", text=t("birthday"))
        self.tree.heading("favorite", text=t("favorite"))

        self.form.configure(text=t("contacts"))
        self.name_label.configure(text=t("name"))
        self.phones_label.configure(text=f"{t('phones')} (csv)")
        self.email_label.configure(text=t("email"))
        self.address_label.configure(text=t("address"))
        self.birthday_label.configure(text=f"{t('birthday')} (YYYY-MM-DD)")
        self.favorite_check.configure(text=t("favorite"))
        self.comment_label.configure(text=t("comment"))

        self.add_button.configure(text=t("add_contact"))
        self.update_button.configure(text=t("update_contact"))
        self.delete_button.configure(text=t("delete"))
        self.copy_phone_button.configure(text=t("copy_phone"))
        self.copy_email_button.configure(text=t("copy_email"))
        self.toggle_favorite_button.configure(text=t("toggle_favorite"))
        self.clear_button.configure(text=t("clear"))

        filter_options = [
            ("all", t("filter_all")),
            ("favorites", t("filter_favorites")),
            ("with_birthday", t("filter_with_birthday")),
            ("without_birthday", t("filter_without_birthday")),
        ]
        self._filter_map = {label: value for value, label in filter_options}
        self.filter_combo["values"] = [label for _, label in filter_options]
        self.filter_var.set(next(label for value, label in filter_options if value == self.filter_value))

        sort_options = [
            ("name", t("sort_name")),
            ("birthday", t("sort_birthday")),
            ("created", t("sort_created")),
            ("updated", t("sort_updated")),
        ]
        self._sort_map = {label: value for value, label in sort_options}
        self.sort_combo["values"] = [label for _, label in sort_options]
        self.sort_var.set(next(label for value, label in sort_options if value == self.sort_value))

    def refresh(self) -> None:
        contacts = self.app.service.list_contacts(
            query=self.query_var.get(),
            filter_by=self.filter_value,
            sort_by=self.sort_value,
        )

        selected = self.selected_contact_id
        self.visible_ids.clear()
        self.tree.delete(*self.tree.get_children())

        for contact in contacts:
            iid = self.tree.insert(
                "",
                "end",
                values=(
                    contact.name,
                    ", ".join(contact.phones),
                    contact.email or "",
                    contact.birthday or "",
                    "*" if contact.favorite else "",
                ),
            )
            self.visible_ids[iid] = contact.id

        if selected is not None:
            self.select_contact(selected)

    def _on_filter_changed(self) -> None:
        self.filter_value = self._filter_map.get(self.filter_var.get(), "all")
        self.refresh()

    def _on_sort_changed(self) -> None:
        self.sort_value = self._sort_map.get(self.sort_var.get(), "name")
        self.refresh()

    def _reset_filters(self) -> None:
        self.query_var.set("")
        self.filter_value = "all"
        self.sort_value = "name"
        self.apply_translations()
        self.refresh()

    def _on_select(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        contact_id = self.visible_ids.get(selected[0])
        if contact_id is None:
            return
        self.selected_contact_id = contact_id
        self._fill_form(contact_id)

    def _fill_form(self, contact_id: int) -> None:
        contact = self.app.service.get_contact(contact_id)
        self.name_var.set(contact.name)
        self.phones_var.set(", ".join(contact.phones))
        self.email_var.set(contact.email or "")
        self.address_var.set(contact.address or "")
        self.birthday_var.set(contact.birthday or "")
        self.favorite_var.set(contact.favorite)
        self.comment_text.delete("1.0", tk.END)
        self.comment_text.insert("1.0", contact.comment)

    def clear_form(self) -> None:
        self.selected_contact_id = None
        self.name_var.set("")
        self.phones_var.set("")
        self.email_var.set("")
        self.address_var.set("")
        self.birthday_var.set("")
        self.favorite_var.set(False)
        self.comment_text.delete("1.0", tk.END)

    def _collect_form(self) -> dict:
        return {
            "name": self.name_var.get().strip(),
            "phones": split_csv(self.phones_var.get()),
            "email": self.email_var.get().strip() or None,
            "address": self.address_var.get().strip() or None,
            "birthday": self.birthday_var.get().strip() or None,
            "comment": self.comment_text.get("1.0", tk.END).strip(),
            "favorite": self.favorite_var.get(),
        }

    def add_contact(self) -> None:
        try:
            payload = self._collect_form()
            contact = self.app.service.add_contact(**payload)
            self.refresh()
            self.select_contact(contact.id)
            self.app.notify_status(f"{self.app.t('add_contact')}: {contact.name}")
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def update_contact(self) -> None:
        if self.selected_contact_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_contact_first"))
            return
        try:
            payload = self._collect_form()
            contact = self.app.service.update_contact(contact_id=self.selected_contact_id, **payload)
            self.refresh()
            self.select_contact(contact.id)
            self.app.notify_status(f"{self.app.t('update_contact')}: {contact.name}")
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def delete_contact(self) -> None:
        if self.selected_contact_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_contact_first"))
            return
        if not dialogs.ask_yes_no(self.app.t("info"), self.app.t("confirm_delete_contact")):
            return
        try:
            self.app.service.delete_contact(self.selected_contact_id)
            self.clear_form()
            self.refresh()
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def copy_phone(self) -> None:
        if self.selected_contact_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_contact_first"))
            return
        contact = self.app.service.get_contact(self.selected_contact_id)
        if not contact.phones:
            return
        self.clipboard_clear()
        self.clipboard_append(contact.phones[0])
        self.app.notify_status(self.app.t("copied_to_clipboard"))

    def copy_email(self) -> None:
        if self.selected_contact_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_contact_first"))
            return
        contact = self.app.service.get_contact(self.selected_contact_id)
        if not contact.email:
            return
        self.clipboard_clear()
        self.clipboard_append(contact.email)
        self.app.notify_status(self.app.t("copied_to_clipboard"))

    def toggle_favorite(self) -> None:
        if self.selected_contact_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_contact_first"))
            return
        contact = self.app.service.toggle_contact_favorite(self.selected_contact_id)
        self.favorite_var.set(contact.favorite)
        self.refresh()
        self.select_contact(contact.id)

    def select_contact(self, contact_id: int) -> None:
        for iid, visible_contact_id in self.visible_ids.items():
            if visible_contact_id == contact_id:
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
                self.selected_contact_id = contact_id
                self._fill_form(contact_id)
                return
