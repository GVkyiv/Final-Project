from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Dict, List

from .utils import ensure_list_of_strings, normalize_tags, now_iso, text_or_none, to_bool


@dataclass
class Contact:
    id: int
    name: str
    phones: List[str] = field(default_factory=list)
    email: str | None = None
    address: str | None = None
    birthday: str | None = None
    comment: str = ""
    favorite: bool = False
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    @classmethod
    def from_dict(cls, raw: Dict[str, object], fallback_id: int) -> "Contact":
        created_at = str(raw.get("created_at") or now_iso())
        return cls(
            id=int(raw.get("id") or fallback_id),
            name=str(raw.get("name") or "").strip() or f"Contact {fallback_id}",
            phones=ensure_list_of_strings(raw.get("phones")),
            email=text_or_none(raw.get("email")),
            address=text_or_none(raw.get("address")),
            birthday=text_or_none(raw.get("birthday")),
            comment=str(raw.get("comment") or "").strip(),
            favorite=to_bool(raw.get("favorite"), default=False),
            created_at=created_at,
            updated_at=str(raw.get("updated_at") or created_at),
        )

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class Note:
    id: int
    title: str
    content: str
    tags: List[str] = field(default_factory=list)
    pinned: bool = False
    favorite: bool = False
    color_label: str = "default"
    created_at: str = field(default_factory=now_iso)
    updated_at: str = field(default_factory=now_iso)

    @classmethod
    def from_dict(cls, raw: Dict[str, object], fallback_id: int) -> "Note":
        note_id = int(raw.get("id") or raw.get("note_id") or fallback_id)
        content = str(raw.get("content") or raw.get("text") or "").strip()
        title = str(raw.get("title") or "").strip()
        if not title:
            title = content.splitlines()[0][:40] if content else f"Note {note_id}"

        created_at = str(raw.get("created_at") or now_iso())
        return cls(
            id=note_id,
            title=title,
            content=content,
            tags=normalize_tags(ensure_list_of_strings(raw.get("tags"))),
            pinned=to_bool(raw.get("pinned"), default=False),
            favorite=to_bool(raw.get("favorite"), default=False),
            color_label=str(raw.get("color_label") or "default"),
            created_at=created_at,
            updated_at=str(raw.get("updated_at") or created_at),
        )

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class AppSettings:
    language: str = "en"
    ui_density: str = "normal"
    data_path: str | None = None

    @classmethod
    def from_raw(cls, raw: Dict[str, object]) -> "AppSettings":
        language = str(raw.get("language") or "en")
        if language not in {"en", "uk"}:
            language = "en"

        density = str(raw.get("ui_density") or "normal")
        if density not in {"compact", "normal"}:
            density = "normal"

        data_path_value = text_or_none(raw.get("data_path"))
        return cls(language=language, ui_density=density, data_path=data_path_value)

    def to_raw(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class AppData:
    contacts: List[Contact] = field(default_factory=list)
    notes: List[Note] = field(default_factory=list)
    next_contact_id: int = 1
    next_note_id: int = 1

    @classmethod
    def from_raw(cls, raw: Dict[str, object]) -> "AppData":
        raw_contacts = raw.get("contacts", [])
        raw_notes = raw.get("notes", [])

        if isinstance(raw_contacts, dict):
            raw_contacts = list(raw_contacts.values())
        if isinstance(raw_notes, dict):
            raw_notes = list(raw_notes.values())

        contacts: List[Contact] = []
        for idx, entry in enumerate(raw_contacts, start=1):
            if isinstance(entry, dict):
                contacts.append(Contact.from_dict(entry, fallback_id=idx))

        notes: List[Note] = []
        for idx, entry in enumerate(raw_notes, start=1):
            if isinstance(entry, dict):
                notes.append(Note.from_dict(entry, fallback_id=idx))

        max_contact_id = max((contact.id for contact in contacts), default=0)
        max_note_id = max((note.id for note in notes), default=0)

        next_contact_id = int(raw.get("next_contact_id") or max_contact_id + 1)
        next_note_id = int(raw.get("next_note_id") or max_note_id + 1)

        return cls(
            contacts=contacts,
            notes=notes,
            next_contact_id=max(next_contact_id, max_contact_id + 1),
            next_note_id=max(next_note_id, max_note_id + 1),
        )

    def to_raw(self) -> Dict[str, object]:
        return {
            "schema_version": 2,
            "contacts": [contact.to_dict() for contact in sorted(self.contacts, key=lambda item: item.name.lower())],
            "notes": [note.to_dict() for note in sorted(self.notes, key=lambda item: item.id)],
            "next_contact_id": self.next_contact_id,
            "next_note_id": self.next_note_id,
        }
