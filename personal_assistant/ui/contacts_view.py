from __future__ import annotations

import tkinter as tk
from tkinter import ttk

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

        self.first_name_var = tk.StringVar()
        self.nickname_var = tk.StringVar()
        self.last_name_var = tk.StringVar()
        self.country_var = tk.StringVar()
        self.country_phone_code_var = tk.StringVar()
        self.phone_number_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.birthday_var = tk.StringVar()
        self.favorite_var = tk.BooleanVar(value=False)

        self.filter_value = "all"
        self.sort_value = "name"
        self._filter_map: dict[str, str] = {}
        self._sort_map: dict[str, str] = {}

        self._country_display_to_internal: dict[str, str] = {}
        self._country_internal_to_display: dict[str, str] = {}

        self._birthday_updating = False
        self.birthday_var.trace_add("write", self._on_birthday_text_changed)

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
            columns=("first_name", "nickname", "last_name", "phone", "email", "country", "birthday", "favorite"),
            show="headings",
            selectmode="browse",
        )
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.form = ttk.LabelFrame(self, padding=10)
        self.form.grid(row=1, column=1, sticky="nsew")
        self.form.columnconfigure(1, weight=1)
        self.form.rowconfigure(10, weight=1)

        self.first_name_label = ttk.Label(self.form)
        self.first_name_label.grid(row=0, column=0, sticky="w", pady=3)
        self.first_name_entry = ttk.Entry(self.form, textvariable=self.first_name_var)
        self.first_name_entry.grid(row=0, column=1, sticky="ew", pady=3)

        self.nickname_label = ttk.Label(self.form)
        self.nickname_label.grid(row=1, column=0, sticky="w", pady=3)
        self.nickname_entry = ttk.Entry(self.form, textvariable=self.nickname_var)
        self.nickname_entry.grid(row=1, column=1, sticky="ew", pady=3)

        self.last_name_label = ttk.Label(self.form)
        self.last_name_label.grid(row=2, column=0, sticky="w", pady=3)
        self.last_name_entry = ttk.Entry(self.form, textvariable=self.last_name_var)
        self.last_name_entry.grid(row=2, column=1, sticky="ew", pady=3)

        self.country_label = ttk.Label(self.form)
        self.country_label.grid(row=3, column=0, sticky="w", pady=3)
        self.country_combo = ttk.Combobox(self.form, textvariable=self.country_var, state="readonly")
        self.country_combo.grid(row=3, column=1, sticky="ew", pady=3)
        self.country_combo.bind("<<ComboboxSelected>>", self._on_country_changed)

        self.country_phone_code_label = ttk.Label(self.form)
        self.country_phone_code_label.grid(row=4, column=0, sticky="w", pady=3)
        self.country_phone_code_entry = ttk.Entry(self.form, textvariable=self.country_phone_code_var)
        self.country_phone_code_entry.grid(row=4, column=1, sticky="ew", pady=3)

        self.phone_number_label = ttk.Label(self.form)
        self.phone_number_label.grid(row=5, column=0, sticky="w", pady=3)
        self.phone_number_entry = ttk.Entry(self.form, textvariable=self.phone_number_var)
        self.phone_number_entry.grid(row=5, column=1, sticky="ew", pady=3)

        self.email_label = ttk.Label(self.form)
        self.email_label.grid(row=6, column=0, sticky="w", pady=3)
        self.email_entry = ttk.Entry(self.form, textvariable=self.email_var)
        self.email_entry.grid(row=6, column=1, sticky="ew", pady=3)

        self.address_label = ttk.Label(self.form)
        self.address_label.grid(row=7, column=0, sticky="w", pady=3)
        self.address_entry = ttk.Entry(self.form, textvariable=self.address_var)
        self.address_entry.grid(row=7, column=1, sticky="ew", pady=3)

        self.birthday_label = ttk.Label(self.form)
        self.birthday_label.grid(row=8, column=0, sticky="w", pady=3)
        self.birthday_entry = ttk.Entry(self.form, textvariable=self.birthday_var)
        self.birthday_entry.grid(row=8, column=1, sticky="ew", pady=3)

        self.favorite_check = ttk.Checkbutton(self.form, variable=self.favorite_var)
        self.favorite_check.grid(row=9, column=1, sticky="w", pady=3)

        self.comment_label = ttk.Label(self.form)
        self.comment_label.grid(row=10, column=0, sticky="nw", pady=3)
        self.comment_text = tk.Text(self.form, height=5, wrap="word")
        self.comment_text.grid(row=10, column=1, sticky="nsew", pady=3)

        self.button_row = ttk.Frame(self.form)
        self.button_row.grid(row=11, column=0, columnspan=2, sticky="ew", pady=(8, 0))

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

    def _current_language(self) -> str:
        return self.app.i18n.language if hasattr(self.app, "i18n") else self.app.service.settings.language

    def _refresh_country_combo(self) -> None:
        language = self._current_language()
        current_internal = self.app.service.country_from_display(self.country_var.get())

        display_values = self.app.service.list_countries(language=language)
        self._country_display_to_internal.clear()
        self._country_internal_to_display.clear()

        for display_name in display_values:
            internal = self.app.service.country_from_display(display_name)
            self._country_display_to_internal[display_name] = internal
            self._country_internal_to_display[internal] = display_name

        self.country_combo["values"] = display_values

        if current_internal:
            self.country_var.set(self._country_internal_to_display.get(current_internal, current_internal))

    @staticmethod
    def _format_birthday_input(raw: str) -> str:
        digits = "".join(ch for ch in str(raw or "") if ch.isdigit())[:8]
        if not digits:
            return ""
        if len(digits) <= 2:
            return f"{digits}/" if len(digits) == 2 else digits
        if len(digits) <= 4:
            body = f"{digits[:2]}/{digits[2:]}"
            return f"{body}/" if len(digits) == 4 else body
        return f"{digits[:2]}/{digits[2:4]}/{digits[4:]}"

    def _on_birthday_text_changed(self, *_args) -> None:
        if self._birthday_updating:
            return
        current = self.birthday_var.get()
        formatted = self._format_birthday_input(current)
        if formatted == current:
            return
        self._birthday_updating = True
        self.birthday_var.set(formatted)
        self._birthday_updating = False

    def apply_translations(self) -> None:
        t = self.app.t
        self.query_label.configure(text=t("query"))
        self.filter_label.configure(text=t("filter"))
        self.sort_label.configure(text=t("sort"))
        self.search_button.configure(text=t("search"))
        self.reset_button.configure(text=t("reset"))

        self.tree.heading("first_name", text=t("first_name"))
        self.tree.heading("nickname", text=t("nickname"))
        self.tree.heading("last_name", text=t("last_name"))
        self.tree.heading("phone", text=t("phone"))
        self.tree.heading("email", text=t("email"))
        self.tree.heading("country", text=t("country"))
        self.tree.heading("birthday", text=t("birthday"))
        self.tree.heading("favorite", text=t("favorite"))

        self.form.configure(text=t("contacts"))
        self.first_name_label.configure(text=t("first_name"))
        self.nickname_label.configure(text=t("nickname"))
        self.last_name_label.configure(text=t("last_name"))
        self.country_label.configure(text=t("country"))
        self.country_phone_code_label.configure(text=t("country_phone_code"))
        self.phone_number_label.configure(text=t("phone_number"))
        self.email_label.configure(text=t("email"))
        self.address_label.configure(text=t("address"))
        self.birthday_label.configure(text=t("birthday_hint"))
        self.favorite_check.configure(text=t("favorite"))
        self.comment_label.configure(text=t("comment"))

        self.add_button.configure(text=t("add_contact"))
        self.update_button.configure(text=t("update_contact"))
        self.delete_button.configure(text=t("delete"))
        self.copy_phone_button.configure(text=t("copy_phone"))
        self.copy_email_button.configure(text=t("copy_email"))
        self.toggle_favorite_button.configure(text=t("toggle_favorite"))
        self.clear_button.configure(text=t("clear"))

        self._refresh_country_combo()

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

        language = self._current_language()
        selected = self.selected_contact_id
        self.visible_ids.clear()
        self.tree.delete(*self.tree.get_children())

        for contact in contacts:
            iid = self.tree.insert(
                "",
                "end",
                values=(
                    contact.first_name,
                    contact.nickname,
                    contact.last_name,
                    self.app.service.get_contact_phone_display(contact),
                    contact.email or "",
                    self.app.service.country_to_display(contact.country, language),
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

    def _on_country_changed(self, _event=None) -> None:
        country_display = self.country_var.get().strip()
        if not country_display:
            return
        country_internal = self._country_display_to_internal.get(
            country_display,
            self.app.service.country_from_display(country_display),
        )
        self.country_phone_code_var.set(self.app.service.get_country_phone_code(country_internal))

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
        language = self._current_language()

        self.first_name_var.set(contact.first_name)
        self.nickname_var.set(contact.nickname)
        self.last_name_var.set(contact.last_name)

        country_display = self._country_internal_to_display.get(
            contact.country,
            self.app.service.country_to_display(contact.country, language),
        )
        self.country_var.set(country_display)

        self.country_phone_code_var.set(contact.country_phone_code)
        self.phone_number_var.set(contact.phone_number)
        self.email_var.set(contact.email or "")
        self.address_var.set(contact.address or "")
        self.birthday_var.set(contact.birthday or "")
        self.favorite_var.set(contact.favorite)
        self.comment_text.delete("1.0", tk.END)
        self.comment_text.insert("1.0", contact.comment)

    def clear_form(self) -> None:
        self.selected_contact_id = None
        self.first_name_var.set("")
        self.nickname_var.set("")
        self.last_name_var.set("")
        self.country_var.set("")
        self.country_phone_code_var.set("")
        self.phone_number_var.set("")
        self.email_var.set("")
        self.address_var.set("")
        self.birthday_var.set("")
        self.favorite_var.set(False)
        self.comment_text.delete("1.0", tk.END)

    def _collect_form(self) -> dict:
        country_display = self.country_var.get().strip()
        country_internal = self._country_display_to_internal.get(
            country_display,
            self.app.service.country_from_display(country_display),
        )

        code = self.country_phone_code_var.get().strip()
        if country_internal and not code:
            code = self.app.service.get_country_phone_code(country_internal)
            self.country_phone_code_var.set(code)

        return {
            "first_name": self.first_name_var.get().strip(),
            "nickname": self.nickname_var.get().strip(),
            "last_name": self.last_name_var.get().strip(),
            "country": country_internal,
            "country_phone_code": code,
            "phone_number": self.phone_number_var.get().strip(),
            "email": self.email_var.get().strip() or None,
            "address": self.address_var.get().strip() or None,
            "birthday": self.birthday_var.get().strip() or None,
            "comment": self.comment_text.get("1.0", tk.END).strip(),
            "favorite": self.favorite_var.get(),
        }

    def _localize_error(self, text: str) -> str:
        message = text.strip()
        if message == "First name is required.":
            return self.app.t("error_first_name_required")
        if message.startswith("Invalid birthday format") or message.startswith("Invalid birthday value"):
            return self.app.t("error_birthday_format")
        if message.startswith("Invalid country phone code"):
            return self.app.t("error_country_phone_code")
        if message.startswith("Invalid phone number") or message.startswith("Phone number should contain"):
            return self.app.t("error_phone_number")
        return message

    def add_contact(self) -> None:
        try:
            payload = self._collect_form()
            contact = self.app.service.add_contact(**payload)
            self.refresh()
            self.select_contact(contact.id)
            self.app.notify_status(f"{self.app.t('add_contact')}: {self.app.service.get_contact_display_name(contact)}")
        except ValueError as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), self._localize_error(str(exc)))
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
            self.app.notify_status(f"{self.app.t('update_contact')}: {self.app.service.get_contact_display_name(contact)}")
        except ValueError as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), self._localize_error(str(exc)))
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
        phone = self.app.service.get_contact_phone_display(contact)
        if not phone:
            return
        self.clipboard_clear()
        self.clipboard_append(phone)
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
