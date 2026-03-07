from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .models import AppData, AppSettings


class JsonStorage:
    def __init__(self, base_dir: Path | None = None, settings_path: Path | None = None) -> None:
        self.base_dir = base_dir or (Path.home() / ".personal_assistant")
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.settings_path = settings_path or (self.base_dir / "settings.json")

    def load_settings(self) -> AppSettings:
        if not self.settings_path.exists():
            return AppSettings()
        try:
            raw = json.loads(self.settings_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Settings file is corrupted: {self.settings_path}") from exc
        if not isinstance(raw, dict):
            raise ValueError("Settings JSON root must be an object.")
        return AppSettings.from_raw(raw)

    def save_settings(self, settings: AppSettings) -> None:
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings_path.write_text(json.dumps(settings.to_raw(), ensure_ascii=False, indent=2), encoding="utf-8")

    def resolve_data_path(self, settings: AppSettings) -> Path:
        if settings.data_path:
            return Path(settings.data_path).expanduser()
        return self.base_dir / "data.json"

    def load_data(self, data_path: Path) -> AppData:
        if not data_path.exists():
            return AppData()
        try:
            raw = json.loads(data_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Data file is corrupted: {data_path}") from exc
        if not isinstance(raw, dict):
            raise ValueError("Data JSON root must be an object.")
        return AppData.from_raw(raw)

    def save_data(self, data: AppData, data_path: Path) -> None:
        data_path.parent.mkdir(parents=True, exist_ok=True)
        data_path.write_text(json.dumps(data.to_raw(), ensure_ascii=False, indent=2), encoding="utf-8")

    def export_json(self, data: AppData, destination: Path) -> None:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(data.to_raw(), ensure_ascii=False, indent=2), encoding="utf-8")

    def import_json(self, source: Path) -> AppData:
        if not source.exists():
            raise ValueError(f"File does not exist: {source}")
        try:
            raw = json.loads(source.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON in file: {source}") from exc
        if not isinstance(raw, dict):
            raise ValueError("Imported JSON root must be an object.")
        return AppData.from_raw(raw)

    def create_backup(self, data: AppData, data_path: Path) -> Path:
        backup_dir = data_path.parent / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"data_backup_{stamp}.json"
        self.export_json(data, backup_path)
        return backup_path
