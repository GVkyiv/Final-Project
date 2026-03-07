from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from personal_assistant.app.services import PersonalAssistantService
from personal_assistant.app.theme import apply_theme
from personal_assistant.app.translations import I18n
from .birthdays_view import BirthdaysView
from .contacts_view import ContactsView
from .dashboard_view import DashboardView
from .notes_view import NotesView
from .search_view import SearchView
from .settings_view import SettingsView


class AppWindow(tk.Tk):
    def __init__(self, service: PersonalAssistantService | None = None) -> None:
        super().__init__()
        self.service = service or PersonalAssistantService()
        self.i18n = I18n(self.service.settings.language)
        self.current_page = "dashboard"

        self.status_var = tk.StringVar(value="")
        self.page_title_var = tk.StringVar(value="")
        self.global_search_var = tk.StringVar()
        self.language_var = tk.StringVar()

        self._lang_map: dict[str, str] = {}
        self._nav_buttons: dict[str, ttk.Button] = {}

        self.title(self.t("app_title"))
        self.geometry("1280x780")
        self.minsize(1100, 700)
        apply_theme(self, self.service.settings.ui_density)

        self._build_layout()
        self.i18n.bind(self.apply_translations)
        self.apply_translations()
        self.refresh_all()
        self.show_page("dashboard")

    def t(self, key: str) -> str:
        return self.i18n.t(key)

    def notify_status(self, text: str) -> None:
        self.status_var.set(text)

    def _build_layout(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        self.sidebar = ttk.Frame(self, padding=8)
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="ns")

        self.topbar = ttk.Frame(self, padding=(8, 8, 8, 4))
        self.topbar.grid(row=0, column=1, sticky="ew")
        self.topbar.columnconfigure(1, weight=1)

        self.content = ttk.Frame(self, padding=(8, 4, 8, 4))
        self.content.grid(row=1, column=1, sticky="nsew")
        self.content.columnconfigure(0, weight=1)
        self.content.rowconfigure(0, weight=1)

        self.page_title_label = ttk.Label(self.topbar, textvariable=self.page_title_var, font=("Segoe UI", 14, "bold"))
        self.page_title_label.grid(row=0, column=0, sticky="w")

        self.global_search_entry = ttk.Entry(self.topbar, textvariable=self.global_search_var)
        self.global_search_entry.grid(row=0, column=1, sticky="ew", padx=(10, 6))
        self.global_search_entry.bind("<Return>", lambda _event: self.run_global_search())

        self.global_search_button = ttk.Button(self.topbar, command=self.run_global_search)
        self.global_search_button.grid(row=0, column=2, padx=(0, 8))

        self.language_label = ttk.Label(self.topbar)
        self.language_label.grid(row=0, column=3, sticky="e", padx=(0, 6))

        self.language_combo = ttk.Combobox(self.topbar, textvariable=self.language_var, state="readonly", width=14)
        self.language_combo.grid(row=0, column=4, sticky="e")
        self.language_combo.bind("<<ComboboxSelected>>", self._on_language_changed)

        self.status_label = ttk.Label(self, textvariable=self.status_var, anchor="w")
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 8))

        nav_order = [
            ("dashboard", "dashboard"),
            ("contacts", "contacts"),
            ("notes", "notes"),
            ("birthdays", "birthdays"),
            ("search", "search_page"),
            ("settings", "settings"),
        ]
        for idx, (page, _key) in enumerate(nav_order):
            button = ttk.Button(self.sidebar, command=lambda value=page: self.show_page(value))
            button.grid(row=idx, column=0, sticky="ew", pady=3)
            self._nav_buttons[page] = button

        self.pages = {
            "dashboard": DashboardView(self.content, self),
            "contacts": ContactsView(self.content, self),
            "notes": NotesView(self.content, self),
            "birthdays": BirthdaysView(self.content, self),
            "search": SearchView(self.content, self),
            "settings": SettingsView(self.content, self),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

    def apply_translations(self) -> None:
        self.title(self.t("app_title"))

        self._nav_buttons["dashboard"].configure(text=self.t("dashboard"))
        self._nav_buttons["contacts"].configure(text=self.t("contacts"))
        self._nav_buttons["notes"].configure(text=self.t("notes"))
        self._nav_buttons["birthdays"].configure(text=self.t("birthdays"))
        self._nav_buttons["search"].configure(text=self.t("search_page"))
        self._nav_buttons["settings"].configure(text=self.t("settings"))

        self.global_search_entry.configure()
        self.global_search_button.configure(text=self.t("search"))
        self.language_label.configure(text=self.t("language"))

        language_options = [("en", "English"), ("uk", "Українська")]
        self._lang_map = {label: code for code, label in language_options}
        self.language_combo["values"] = [label for _, label in language_options]

        current_lang = self.i18n.language
        self.language_var.set(next(label for code, label in language_options if code == current_lang))

        self.show_page(self.current_page)
        self.notify_status(self.t("status_ready"))

        for page in self.pages.values():
            page.apply_translations()

    def show_page(self, page: str) -> None:
        if page not in self.pages:
            return
        self.current_page = page
        self.pages[page].tkraise()
        self.pages[page].refresh()
        title_key = "search_page" if page == "search" else page
        self.page_title_var.set(self.t(title_key))

    def refresh_all(self) -> None:
        for page in self.pages.values():
            page.refresh()

    def run_global_search(self) -> None:
        query = self.global_search_var.get().strip()
        self.show_page("search")
        self.pages["search"].run_search(query)

    def open_contact(self, contact_id: int) -> None:
        self.show_page("contacts")
        self.pages["contacts"].select_contact(contact_id)

    def open_note(self, note_id: int) -> None:
        self.show_page("notes")
        self.pages["notes"].select_note(note_id)

    def _on_language_changed(self, _event=None) -> None:
        code = self._lang_map.get(self.language_var.get())
        if not code:
            return
        try:
            self.service.set_language(code)
            self.i18n.set_language(code)
        except Exception as exc:  # pragma: no cover - GUI runtime
            self.notify_status(str(exc))

    def set_density(self, density: str) -> None:
        try:
            self.service.set_ui_density(density)
            apply_theme(self, density)
            self.refresh_all()
        except Exception as exc:  # pragma: no cover - GUI runtime
            self.notify_status(str(exc))
