from __future__ import annotations

import os
import subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from . import dialogs


class SettingsView(ttk.Frame):
    def __init__(self, parent: ttk.Frame, app) -> None:
        super().__init__(parent, padding=10)
        self.app = app

        self.data_path_var = tk.StringVar()
        self.density_var = tk.StringVar()
        self._density_map: dict[str, str] = {}

        self.columnconfigure(1, weight=1)

        self.data_path_label = ttk.Label(self)
        self.data_path_label.grid(row=0, column=0, sticky="w", pady=4)
        self.data_path_entry = ttk.Entry(self, textvariable=self.data_path_var, state="readonly")
        self.data_path_entry.grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=4)

        self.open_folder_button = ttk.Button(self, command=self._open_data_folder)
        self.open_folder_button.grid(row=1, column=0, sticky="w", pady=4)

        self.change_path_button = ttk.Button(self, command=self._change_data_path)
        self.change_path_button.grid(row=1, column=1, sticky="w", padx=(8, 0), pady=4)

        self.export_button = ttk.Button(self, command=self._export_json)
        self.export_button.grid(row=2, column=0, sticky="w", pady=4)

        self.import_button = ttk.Button(self, command=self._import_json)
        self.import_button.grid(row=2, column=1, sticky="w", padx=(8, 0), pady=4)

        self.backup_button = ttk.Button(self, command=self._create_backup)
        self.backup_button.grid(row=3, column=0, sticky="w", pady=4)

        self.density_label = ttk.Label(self)
        self.density_label.grid(row=4, column=0, sticky="w", pady=4)
        self.density_combo = ttk.Combobox(self, textvariable=self.density_var, state="readonly", width=18)
        self.density_combo.grid(row=4, column=1, sticky="w", padx=(8, 0), pady=4)
        self.density_combo.bind("<<ComboboxSelected>>", self._on_density_changed)

        self.apply_translations()
        self.refresh()

    def apply_translations(self) -> None:
        t = self.app.t
        self.data_path_label.configure(text=t("data_path"))
        self.open_folder_button.configure(text=t("open_data_folder"))
        self.change_path_button.configure(text=t("change_data_file"))
        self.export_button.configure(text=t("export_json"))
        self.import_button.configure(text=t("import_json"))
        self.backup_button.configure(text=t("create_backup"))
        self.density_label.configure(text=t("ui_density"))

        options = [("compact", t("compact")), ("normal", t("normal"))]
        self._density_map = {label: value for value, label in options}
        self.density_combo["values"] = [label for _, label in options]

        current = self.app.service.settings.ui_density
        self.density_var.set(next(label for value, label in options if value == current))

    def refresh(self) -> None:
        self.data_path_var.set(str(self.app.service.get_data_path()))

    def _open_data_folder(self) -> None:
        folder = self.app.service.get_data_folder()
        try:
            if os.name == "nt":
                os.startfile(folder)  # type: ignore[attr-defined]
            elif os.name == "posix":
                subprocess.Popen(["xdg-open", str(folder)])
            else:
                dialogs.show_info(self.app.t("info"), str(folder))
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _change_data_path(self) -> None:
        path = dialogs.ask_data_path(self.app.service.get_data_folder())
        if not path:
            return
        try:
            self.app.service.set_data_path(Path(path))
            self.refresh()
            self.app.refresh_all()
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _export_json(self) -> None:
        path = dialogs.ask_export_path(self.app.service.get_data_folder())
        if not path:
            return
        try:
            self.app.service.export_json(Path(path))
            dialogs.show_info(self.app.t("info"), self.app.t("export_done"))
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _import_json(self) -> None:
        path = dialogs.ask_import_path(self.app.service.get_data_folder())
        if not path:
            return
        try:
            self.app.service.import_json(Path(path))
            self.refresh()
            self.app.refresh_all()
            dialogs.show_info(self.app.t("info"), self.app.t("import_done"))
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _create_backup(self) -> None:
        try:
            backup = self.app.service.create_backup()
            dialogs.show_info(self.app.t("info"), f"{self.app.t('backup_created')} {backup}")
        except Exception as exc:  # pragma: no cover - GUI runtime
            dialogs.show_error(self.app.t("error"), str(exc))

    def _on_density_changed(self, _event=None) -> None:
        value = self._density_map.get(self.density_var.get())
        if not value:
            return
        self.app.set_density(value)
