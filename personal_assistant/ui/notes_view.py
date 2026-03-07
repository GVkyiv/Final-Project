from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from personal_assistant.app.utils import split_csv
from . import dialogs


class NotesView(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkFrame, app) -> None:
        super().__init__(parent)
        self.app = app
        self.selected_note_id: int | None = None

        self.query_var = tk.StringVar()
        self.tag_var = tk.StringVar()
        self.filter_var = tk.StringVar()
        self.sort_var = tk.StringVar()

        self.title_var = tk.StringVar()
        self.tags_var = tk.StringVar()
        self.color_label_var = tk.StringVar(value="default")
        self.pinned_var = tk.BooleanVar(value=False)
        self.favorite_var = tk.BooleanVar(value=False)
        self.created_at_var = tk.StringVar()
        self.updated_at_var = tk.StringVar()

        self.filter_value = "all"
        self.sort_value = "updated"
        self._filter_map: dict[str, str] = {}
        self._sort_map: dict[str, str] = {}

        self._note_buttons: dict[int, ctk.CTkButton] = {}

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(1, weight=1)

        self._build_layout()
        self.apply_translations()

    def _build_layout(self) -> None:
        pad = self.app.ui_tokens.outer_pad
        gap = self.app.ui_tokens.section_gap

        self.controls = ctk.CTkFrame(self, corner_radius=self.app.ui_tokens.corner_radius)
        self.controls.grid(row=0, column=0, columnspan=2, sticky="ew", padx=pad, pady=(pad, gap))
        self.controls.grid_columnconfigure(1, weight=1)
        self.controls.grid_columnconfigure(3, weight=1)

        self.query_label = ctk.CTkLabel(self.controls)
        self.query_label.grid(row=0, column=0, sticky="w", padx=(12, 6), pady=10)
        self.query_entry = ctk.CTkEntry(self.controls, textvariable=self.query_var)
        self.query_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=10)

        self.tag_label = ctk.CTkLabel(self.controls)
        self.tag_label.grid(row=0, column=2, sticky="w", padx=(0, 6), pady=10)
        self.tag_entry = ctk.CTkEntry(self.controls, textvariable=self.tag_var)
        self.tag_entry.grid(row=0, column=3, sticky="ew", padx=(0, 10), pady=10)

        self.filter_label = ctk.CTkLabel(self.controls)
        self.filter_label.grid(row=0, column=4, sticky="w", padx=(0, 6), pady=10)
        self.filter_menu = ctk.CTkOptionMenu(self.controls, variable=self.filter_var, values=[], command=self._on_filter_changed)
        self.filter_menu.grid(row=0, column=5, padx=(0, 10), pady=10)

        self.sort_label = ctk.CTkLabel(self.controls)
        self.sort_label.grid(row=0, column=6, sticky="w", padx=(0, 6), pady=10)
        self.sort_menu = ctk.CTkOptionMenu(self.controls, variable=self.sort_var, values=[], command=self._on_sort_changed)
        self.sort_menu.grid(row=0, column=7, padx=(0, 10), pady=10)

        self.search_button = ctk.CTkButton(self.controls, width=96, command=self.refresh)
        self.search_button.grid(row=0, column=8, padx=(0, 8), pady=10)
        self.reset_button = ctk.CTkButton(self.controls, width=96, command=self._reset_filters)
        self.reset_button.grid(row=0, column=9, padx=(0, 12), pady=10)

        self.list_panel = ctk.CTkFrame(self, corner_radius=self.app.ui_tokens.corner_radius)
        self.list_panel.grid(row=1, column=0, sticky="nsew", padx=(pad, gap), pady=(0, pad))
        self.list_panel.grid_rowconfigure(1, weight=1)
        self.list_panel.grid_columnconfigure(0, weight=1)

        self.list_title = ctk.CTkLabel(self.list_panel, font=("Segoe UI Semibold", 16), anchor="w")
        self.list_title.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))

        self.list_scroll = ctk.CTkScrollableFrame(self.list_panel, corner_radius=self.app.ui_tokens.corner_radius)
        self.list_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.list_scroll.grid_columnconfigure(0, weight=1)

        self.form = ctk.CTkFrame(self, corner_radius=self.app.ui_tokens.corner_radius)
        self.form.grid(row=1, column=1, sticky="nsew", padx=(0, pad), pady=(0, pad))
        self.form.grid_columnconfigure(1, weight=1)
        self.form.grid_rowconfigure(2, weight=1)

        self.form_title = ctk.CTkLabel(self.form, font=("Segoe UI Semibold", 16), anchor="w")
        self.form_title.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 8))

        self.title_label = ctk.CTkLabel(self.form)
        self.title_label.grid(row=1, column=0, sticky="w", padx=(12, 6), pady=4)
        self.title_entry = ctk.CTkEntry(self.form, textvariable=self.title_var)
        self.title_entry.grid(row=1, column=1, sticky="ew", padx=(0, 12), pady=4)

        self.content_label = ctk.CTkLabel(self.form)
        self.content_label.grid(row=2, column=0, sticky="nw", padx=(12, 6), pady=4)
        self.content_text = ctk.CTkTextbox(self.form, height=180)
        self.content_text.grid(row=2, column=1, sticky="nsew", padx=(0, 12), pady=4)

        self.tags_label = ctk.CTkLabel(self.form)
        self.tags_label.grid(row=3, column=0, sticky="w", padx=(12, 6), pady=4)
        self.tags_entry = ctk.CTkEntry(self.form, textvariable=self.tags_var)
        self.tags_entry.grid(row=3, column=1, sticky="ew", padx=(0, 12), pady=4)

        self.color_label = ctk.CTkLabel(self.form)
        self.color_label.grid(row=4, column=0, sticky="w", padx=(12, 6), pady=4)
        self.color_combo = ctk.CTkComboBox(
            self.form,
            variable=self.color_label_var,
            state="readonly",
            values=["default", "blue", "green", "yellow", "red"],
        )
        self.color_combo.grid(row=4, column=1, sticky="ew", padx=(0, 12), pady=4)

        self.pinned_check = ctk.CTkCheckBox(self.form, variable=self.pinned_var, onvalue=True, offvalue=False)
        self.pinned_check.grid(row=5, column=1, sticky="w", padx=(0, 12), pady=4)

        self.favorite_check = ctk.CTkCheckBox(self.form, variable=self.favorite_var, onvalue=True, offvalue=False)
        self.favorite_check.grid(row=6, column=1, sticky="w", padx=(0, 12), pady=4)

        self.created_at_label = ctk.CTkLabel(self.form)
        self.created_at_label.grid(row=7, column=0, sticky="w", padx=(12, 6), pady=4)
        self.created_at_value = ctk.CTkLabel(self.form, textvariable=self.created_at_var, anchor="w")
        self.created_at_value.grid(row=7, column=1, sticky="w", padx=(0, 12), pady=4)

        self.updated_at_label = ctk.CTkLabel(self.form)
        self.updated_at_label.grid(row=8, column=0, sticky="w", padx=(12, 6), pady=4)
        self.updated_at_value = ctk.CTkLabel(self.form, textvariable=self.updated_at_var, anchor="w")
        self.updated_at_value.grid(row=8, column=1, sticky="w", padx=(0, 12), pady=4)

        self.button_row = ctk.CTkFrame(self.form, fg_color="transparent")
        self.button_row.grid(row=9, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 12))
        for idx in range(3):
            self.button_row.grid_columnconfigure(idx, weight=1)

        self.add_button = ctk.CTkButton(self.button_row, command=self.add_note)
        self.add_button.grid(row=0, column=0, padx=4, pady=4, sticky="ew")
        self.update_button = ctk.CTkButton(self.button_row, command=self.update_note)
        self.update_button.grid(row=0, column=1, padx=4, pady=4, sticky="ew")
        self.delete_button = ctk.CTkButton(self.button_row, command=self.delete_note)
        self.delete_button.grid(row=0, column=2, padx=4, pady=4, sticky="ew")

        self.toggle_pinned_button = ctk.CTkButton(self.button_row, command=self.toggle_pinned)
        self.toggle_pinned_button.grid(row=1, column=0, padx=4, pady=4, sticky="ew")
        self.toggle_favorite_button = ctk.CTkButton(self.button_row, command=self.toggle_favorite)
        self.toggle_favorite_button.grid(row=1, column=1, padx=4, pady=4, sticky="ew")
        self.clear_button = ctk.CTkButton(self.button_row, command=self.clear_form)
        self.clear_button.grid(row=1, column=2, padx=4, pady=4, sticky="ew")

    def apply_translations(self) -> None:
        t = self.app.t
        self.query_label.configure(text=t("query"))
        self.tag_label.configure(text=t("tag"))
        self.filter_label.configure(text=t("filter"))
        self.sort_label.configure(text=t("sort"))
        self.search_button.configure(text=t("search"))
        self.reset_button.configure(text=t("reset"))

        self.list_title.configure(text=t("notes_list"))
        self.form_title.configure(text=t("note_form"))
        self.title_label.configure(text=t("title"))
        self.content_label.configure(text=t("content"))
        self.tags_label.configure(text=f"{t('tags')} (csv)")
        self.color_label.configure(text=t("color_label"))
        self.pinned_check.configure(text=t("pinned"))
        self.favorite_check.configure(text=t("favorite"))
        self.created_at_label.configure(text=t("created_at"))
        self.updated_at_label.configure(text=t("updated_at"))

        self.add_button.configure(text=t("add_note"))
        self.update_button.configure(text=t("update_note"))
        self.delete_button.configure(text=t("delete"))
        self.toggle_pinned_button.configure(text=t("toggle_pinned"))
        self.toggle_favorite_button.configure(text=t("toggle_favorite"))
        self.clear_button.configure(text=t("clear"))

        filter_options = [
            ("all", t("filter_all")),
            ("pinned", t("filter_pinned")),
            ("favorites", t("filter_favorites")),
        ]
        self._filter_map = {label: value for value, label in filter_options}
        filter_labels = [label for _, label in filter_options]
        self.filter_menu.configure(values=filter_labels)
        selected_filter = next(label for value, label in filter_options if value == self.filter_value)
        self.filter_var.set(selected_filter)

        sort_options = [
            ("updated", t("sort_updated")),
            ("created", t("sort_created")),
            ("title", t("sort_title")),
        ]
        self._sort_map = {label: value for value, label in sort_options}
        sort_labels = [label for _, label in sort_options]
        self.sort_menu.configure(values=sort_labels)
        selected_sort = next(label for value, label in sort_options if value == self.sort_value)
        self.sort_var.set(selected_sort)

    def refresh(self) -> None:
        notes = self.app.service.list_notes(
            query=self.query_var.get(),
            tag=self.tag_var.get(),
            filter_by=self.filter_value,
            sort_by=self.sort_value,
        )

        for widget in self.list_scroll.winfo_children():
            widget.destroy()
        self._note_buttons.clear()

        if not notes:
            empty = ctk.CTkLabel(self.list_scroll, text=self.app.t("no_notes"), anchor="w")
            empty.grid(row=0, column=0, sticky="ew", padx=6, pady=6)
            return

        for idx, note in enumerate(notes):
            preview = note.content.replace("\n", " ").strip()
            if len(preview) > 70:
                preview = f"{preview[:70]}..."

            markers = []
            if note.pinned:
                markers.append("[P]")
            if note.favorite:
                markers.append("[F]")
            marker_text = f" {' '.join(markers)}" if markers else ""

            tags = ", ".join(note.tags) if note.tags else "-"
            footer = f"{self.app.t('created_at')}: {note.created_at} | {tags}"

            button = ctk.CTkButton(
                self.list_scroll,
                text=f"{note.title}{marker_text}\n{preview}\n{footer}",
                anchor="w",                height=78,
                corner_radius=self.app.ui_tokens.corner_radius,
                command=lambda nid=note.id: self.select_note(nid),
            )
            button.grid(row=idx, column=0, sticky="ew", padx=6, pady=4)
            self._note_buttons[note.id] = button
        if self.selected_note_id in self._note_buttons:
            self._apply_note_selection_style()
            self._fill_form(self.selected_note_id)
        else:
            self._apply_note_selection_style()

    def _apply_note_selection_style(self) -> None:
        for note_id, button in self._note_buttons.items():
            if note_id == self.selected_note_id:
                button.configure(
                    fg_color=("#2E7EC7", "#1F6AA5"),
                    hover_color=("#2A6EAF", "#17517E"),
                    text_color=("#FFFFFF", "#FFFFFF"),
                )
            else:
                button.configure(
                    fg_color=("#E6EAF0", "#29323D"),
                    hover_color=("#D9E0E9", "#313C4A"),
                    text_color=("#111111", "#F0F0F0"),
                )

    def _on_filter_changed(self, _value: str | None = None) -> None:
        self.filter_value = self._filter_map.get(self.filter_var.get(), "all")
        self.refresh()

    def _on_sort_changed(self, _value: str | None = None) -> None:
        self.sort_value = self._sort_map.get(self.sort_var.get(), "updated")
        self.refresh()

    def _reset_filters(self) -> None:
        self.query_var.set("")
        self.tag_var.set("")
        self.filter_value = "all"
        self.sort_value = "updated"
        self.apply_translations()
        self.refresh()

    def _fill_form(self, note_id: int) -> None:
        note = self.app.service.get_note(note_id)
        self.title_var.set(note.title)
        self.tags_var.set(", ".join(note.tags))
        self.color_label_var.set(note.color_label)
        self.pinned_var.set(note.pinned)
        self.favorite_var.set(note.favorite)
        self.created_at_var.set(note.created_at)
        self.updated_at_var.set(note.updated_at)
        self.content_text.delete("1.0", "end")
        self.content_text.insert("1.0", note.content)

    def clear_form(self) -> None:
        self.selected_note_id = None
        self.title_var.set("")
        self.tags_var.set("")
        self.color_label_var.set("default")
        self.pinned_var.set(False)
        self.favorite_var.set(False)
        self.created_at_var.set("")
        self.updated_at_var.set("")
        self.content_text.delete("1.0", "end")
        self._apply_note_selection_style()

    def _collect_form(self) -> dict:
        return {
            "title": self.title_var.get().strip(),
            "content": self.content_text.get("1.0", "end").strip(),
            "tags": split_csv(self.tags_var.get()),
            "pinned": self.pinned_var.get(),
            "favorite": self.favorite_var.get(),
            "color_label": self.color_label_var.get(),
        }

    def add_note(self) -> None:
        try:
            payload = self._collect_form()
            note = self.app.service.add_note(**payload)
            self.refresh()
            self.select_note(note.id)
            self.app.notify_status(f"{self.app.t('add_note')}: {note.title}")
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def update_note(self) -> None:
        if self.selected_note_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_note_first"))
            return
        try:
            payload = self._collect_form()
            note = self.app.service.update_note(note_id=self.selected_note_id, **payload)
            self.refresh()
            self.select_note(note.id)
            self.app.notify_status(f"{self.app.t('update_note')}: {note.title}")
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def delete_note(self) -> None:
        if self.selected_note_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_note_first"))
            return
        if not dialogs.ask_yes_no(self.app.t("info"), self.app.t("confirm_delete_note")):
            return
        try:
            self.app.service.delete_note(self.selected_note_id)
            self.clear_form()
            self.refresh()
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def toggle_pinned(self) -> None:
        if self.selected_note_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_note_first"))
            return
        note = self.app.service.toggle_note_pinned(self.selected_note_id)
        self.refresh()
        self.select_note(note.id)

    def toggle_favorite(self) -> None:
        if self.selected_note_id is None:
            dialogs.show_info(self.app.t("info"), self.app.t("select_note_first"))
            return
        note = self.app.service.toggle_note_favorite(self.selected_note_id)
        self.refresh()
        self.select_note(note.id)

    def select_note(self, note_id: int) -> None:
        self.selected_note_id = note_id
        if note_id not in self._note_buttons:
            self.refresh()
            if note_id not in self._note_buttons:
                return
        self._apply_note_selection_style()
        self._fill_form(note_id)
        self._note_buttons[note_id].focus_set()


