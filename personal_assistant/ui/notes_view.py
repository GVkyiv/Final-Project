from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from personal_assistant.app.utils import split_csv
from . import dialogs


class NotesView(ttk.Frame):
    def __init__(self, parent: ttk.Frame, app) -> None:
        super().__init__(parent, padding=10)
        self.app = app
        self.selected_note_id: int | None = None
        self.visible_ids: dict[str, int] = {}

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

        self.columnconfigure(0, weight=2)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        self.controls = ttk.Frame(self)
        self.controls.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        for idx in range(10):
            self.controls.columnconfigure(idx, weight=1 if idx in {1, 3} else 0)

        self.query_label = ttk.Label(self.controls)
        self.query_label.grid(row=0, column=0, sticky="w")
        self.query_entry = ttk.Entry(self.controls, textvariable=self.query_var)
        self.query_entry.grid(row=0, column=1, sticky="ew", padx=(4, 8))

        self.tag_label = ttk.Label(self.controls)
        self.tag_label.grid(row=0, column=2, sticky="w")
        self.tag_entry = ttk.Entry(self.controls, textvariable=self.tag_var)
        self.tag_entry.grid(row=0, column=3, sticky="ew", padx=(4, 8))

        self.filter_label = ttk.Label(self.controls)
        self.filter_label.grid(row=0, column=4, sticky="w")
        self.filter_combo = ttk.Combobox(self.controls, textvariable=self.filter_var, state="readonly", width=14)
        self.filter_combo.grid(row=0, column=5, sticky="w", padx=(4, 8))
        self.filter_combo.bind("<<ComboboxSelected>>", lambda _event: self._on_filter_changed())

        self.sort_label = ttk.Label(self.controls)
        self.sort_label.grid(row=0, column=6, sticky="w")
        self.sort_combo = ttk.Combobox(self.controls, textvariable=self.sort_var, state="readonly", width=14)
        self.sort_combo.grid(row=0, column=7, sticky="w", padx=(4, 8))
        self.sort_combo.bind("<<ComboboxSelected>>", lambda _event: self._on_sort_changed())

        self.search_button = ttk.Button(self.controls, command=self.refresh)
        self.search_button.grid(row=0, column=8, padx=4)
        self.reset_button = ttk.Button(self.controls, command=self._reset_filters)
        self.reset_button.grid(row=0, column=9, padx=4)

        self.tree = ttk.Treeview(
            self,
            columns=("title", "preview", "tags", "pinned", "favorite", "created", "updated"),
            show="headings",
            selectmode="browse",
        )
        self.tree.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.form = ttk.LabelFrame(self, padding=10)
        self.form.grid(row=1, column=1, sticky="nsew")
        self.form.columnconfigure(1, weight=1)
        self.form.rowconfigure(1, weight=1)

        self.title_label = ttk.Label(self.form)
        self.title_label.grid(row=0, column=0, sticky="w", pady=3)
        self.title_entry = ttk.Entry(self.form, textvariable=self.title_var)
        self.title_entry.grid(row=0, column=1, sticky="ew", pady=3)

        self.content_label = ttk.Label(self.form)
        self.content_label.grid(row=1, column=0, sticky="nw", pady=3)
        self.content_text = tk.Text(self.form, height=8, wrap="word")
        self.content_text.grid(row=1, column=1, sticky="nsew", pady=3)

        self.tags_label = ttk.Label(self.form)
        self.tags_label.grid(row=2, column=0, sticky="w", pady=3)
        self.tags_entry = ttk.Entry(self.form, textvariable=self.tags_var)
        self.tags_entry.grid(row=2, column=1, sticky="ew", pady=3)

        self.color_label = ttk.Label(self.form)
        self.color_label.grid(row=3, column=0, sticky="w", pady=3)
        self.color_combo = ttk.Combobox(
            self.form,
            textvariable=self.color_label_var,
            state="readonly",
            values=["default", "blue", "green", "yellow", "red"],
        )
        self.color_combo.grid(row=3, column=1, sticky="ew", pady=3)

        self.pinned_check = ttk.Checkbutton(self.form, variable=self.pinned_var)
        self.pinned_check.grid(row=4, column=1, sticky="w", pady=3)
        self.favorite_check = ttk.Checkbutton(self.form, variable=self.favorite_var)
        self.favorite_check.grid(row=5, column=1, sticky="w", pady=3)

        self.created_at_label = ttk.Label(self.form)
        self.created_at_label.grid(row=6, column=0, sticky="w", pady=3)
        self.created_at_value = ttk.Label(self.form, textvariable=self.created_at_var)
        self.created_at_value.grid(row=6, column=1, sticky="w", pady=3)

        self.updated_at_label = ttk.Label(self.form)
        self.updated_at_label.grid(row=7, column=0, sticky="w", pady=3)
        self.updated_at_value = ttk.Label(self.form, textvariable=self.updated_at_var)
        self.updated_at_value.grid(row=7, column=1, sticky="w", pady=3)

        self.button_row = ttk.Frame(self.form)
        self.button_row.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(8, 0))

        self.add_button = ttk.Button(self.button_row, command=self.add_note)
        self.add_button.grid(row=0, column=0, padx=2, pady=2)
        self.update_button = ttk.Button(self.button_row, command=self.update_note)
        self.update_button.grid(row=0, column=1, padx=2, pady=2)
        self.delete_button = ttk.Button(self.button_row, command=self.delete_note)
        self.delete_button.grid(row=0, column=2, padx=2, pady=2)
        self.toggle_pinned_button = ttk.Button(self.button_row, command=self.toggle_pinned)
        self.toggle_pinned_button.grid(row=1, column=0, padx=2, pady=2)
        self.toggle_favorite_button = ttk.Button(self.button_row, command=self.toggle_favorite)
        self.toggle_favorite_button.grid(row=1, column=1, padx=2, pady=2)
        self.clear_button = ttk.Button(self.button_row, command=self.clear_form)
        self.clear_button.grid(row=1, column=2, padx=2, pady=2)

        self.apply_translations()

    def apply_translations(self) -> None:
        t = self.app.t
        self.query_label.configure(text=t("query"))
        self.tag_label.configure(text=t("tag"))
        self.filter_label.configure(text=t("filter"))
        self.sort_label.configure(text=t("sort"))
        self.search_button.configure(text=t("search"))
        self.reset_button.configure(text=t("reset"))

        self.tree.heading("title", text=t("title"))
        self.tree.heading("preview", text=t("notes_preview"))
        self.tree.heading("tags", text=t("tags"))
        self.tree.heading("pinned", text=t("pinned"))
        self.tree.heading("favorite", text=t("favorite"))
        self.tree.heading("created", text=t("created_at"))
        self.tree.heading("updated", text=t("updated_at"))

        self.form.configure(text=t("notes"))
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
        self.filter_combo["values"] = [label for _, label in filter_options]
        self.filter_var.set(next(label for value, label in filter_options if value == self.filter_value))

        sort_options = [
            ("updated", t("sort_updated")),
            ("created", t("sort_created")),
            ("title", t("sort_title")),
        ]
        self._sort_map = {label: value for value, label in sort_options}
        self.sort_combo["values"] = [label for _, label in sort_options]
        self.sort_var.set(next(label for value, label in sort_options if value == self.sort_value))

    def refresh(self) -> None:
        notes = self.app.service.list_notes(
            query=self.query_var.get(),
            tag=self.tag_var.get(),
            filter_by=self.filter_value,
            sort_by=self.sort_value,
        )

        selected = self.selected_note_id
        self.visible_ids.clear()
        self.tree.delete(*self.tree.get_children())

        for note in notes:
            preview = note.content.replace("\n", " ").strip()
            if len(preview) > 55:
                preview = f"{preview[:55]}..."
            iid = self.tree.insert(
                "",
                "end",
                values=(
                    note.title,
                    preview,
                    ", ".join(note.tags),
                    "*" if note.pinned else "",
                    "*" if note.favorite else "",
                    note.created_at,
                    note.updated_at,
                ),
            )
            self.visible_ids[iid] = note.id

        if selected is not None:
            self.select_note(selected)

    def _on_filter_changed(self) -> None:
        self.filter_value = self._filter_map.get(self.filter_var.get(), "all")
        self.refresh()

    def _on_sort_changed(self) -> None:
        self.sort_value = self._sort_map.get(self.sort_var.get(), "updated")
        self.refresh()

    def _reset_filters(self) -> None:
        self.query_var.set("")
        self.tag_var.set("")
        self.filter_value = "all"
        self.sort_value = "updated"
        self.apply_translations()
        self.refresh()

    def _on_select(self, _event=None) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        note_id = self.visible_ids.get(selected[0])
        if note_id is None:
            return
        self.selected_note_id = note_id
        self._fill_form(note_id)

    def _fill_form(self, note_id: int) -> None:
        note = self.app.service.get_note(note_id)
        self.title_var.set(note.title)
        self.tags_var.set(", ".join(note.tags))
        self.color_label_var.set(note.color_label)
        self.pinned_var.set(note.pinned)
        self.favorite_var.set(note.favorite)
        self.created_at_var.set(note.created_at)
        self.updated_at_var.set(note.updated_at)
        self.content_text.delete("1.0", tk.END)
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
        self.content_text.delete("1.0", tk.END)

    def _collect_form(self) -> dict:
        return {
            "title": self.title_var.get().strip(),
            "content": self.content_text.get("1.0", tk.END).strip(),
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
        for iid, visible_note_id in self.visible_ids.items():
            if visible_note_id == note_id:
                self.tree.selection_set(iid)
                self.tree.focus(iid)
                self.tree.see(iid)
                self.selected_note_id = note_id
                self._fill_form(note_id)
                return
