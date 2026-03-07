from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .models import AppData, Contact, Note
from .storage import JsonStorage
from .utils import next_birthday_date, normalize_name, normalize_tags, now_iso
from .validators import validate_birthday, validate_email, validate_phone, validate_required


class PersonalAssistantService:
    def __init__(self, storage: JsonStorage | None = None) -> None:
        self.storage = storage or JsonStorage()
        self.settings = self.storage.load_settings()
        self.data_path = self.storage.resolve_data_path(self.settings)
        self.data = self.storage.load_data(self.data_path)
        self._persist_settings()

    def _persist_settings(self) -> None:
        self.storage.save_settings(self.settings)

    def _autosave(self) -> None:
        self.storage.save_data(self.data, self.data_path)

    @staticmethod
    def _safe_dt(raw: str) -> datetime:
        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            return datetime.fromtimestamp(0)

    def _contact_index(self, contact_id: int) -> int:
        for index, contact in enumerate(self.data.contacts):
            if contact.id == contact_id:
                return index
        raise ValueError(f"Contact not found: {contact_id}")

    def _note_index(self, note_id: int) -> int:
        for index, note in enumerate(self.data.notes):
            if note.id == note_id:
                return index
        raise ValueError(f"Note not found: {note_id}")

    def get_contact(self, contact_id: int) -> Contact:
        return self.data.contacts[self._contact_index(contact_id)]

    def get_note(self, note_id: int) -> Note:
        return self.data.notes[self._note_index(note_id)]

    def list_contacts(self, query: str = "", filter_by: str = "all", sort_by: str = "name") -> List[Contact]:
        query_l = query.strip().lower()
        contacts = list(self.data.contacts)

        if query_l:
            filtered: List[Contact] = []
            for contact in contacts:
                haystack = [
                    contact.name.lower(),
                    (contact.email or "").lower(),
                    (contact.address or "").lower(),
                    contact.comment.lower(),
                    " ".join(contact.phones).lower(),
                ]
                if any(query_l in part for part in haystack):
                    filtered.append(contact)
            contacts = filtered

        if filter_by == "favorites":
            contacts = [contact for contact in contacts if contact.favorite]
        elif filter_by == "with_birthday":
            contacts = [contact for contact in contacts if contact.birthday]
        elif filter_by == "without_birthday":
            contacts = [contact for contact in contacts if not contact.birthday]

        if sort_by == "birthday":
            contacts.sort(key=lambda item: (item.birthday is None, item.birthday or "9999-99-99", item.name.lower()))
        elif sort_by == "created":
            contacts.sort(key=lambda item: self._safe_dt(item.created_at), reverse=True)
        elif sort_by == "updated":
            contacts.sort(key=lambda item: self._safe_dt(item.updated_at), reverse=True)
        else:
            contacts.sort(key=lambda item: item.name.lower())

        return contacts

    def add_contact(
        self,
        name: str,
        phones: Optional[List[str]] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        birthday: Optional[str] = None,
        comment: str = "",
        favorite: bool = False,
    ) -> Contact:
        prepared_name = validate_required(name, "Name")
        if any(normalize_name(contact.name) == normalize_name(prepared_name) for contact in self.data.contacts):
            raise ValueError(f"Contact already exists: {prepared_name}")

        prepared_phones = sorted(set(validate_phone(phone) for phone in (phones or []) if phone.strip()))
        prepared_email = validate_email(email) if email else None
        prepared_birthday = validate_birthday(birthday) if birthday else None
        prepared_address = address.strip() if address else None
        prepared_comment = comment.strip()

        stamp = now_iso()
        contact = Contact(
            id=self.data.next_contact_id,
            name=prepared_name,
            phones=prepared_phones,
            email=prepared_email,
            address=prepared_address,
            birthday=prepared_birthday,
            comment=prepared_comment,
            favorite=favorite,
            created_at=stamp,
            updated_at=stamp,
        )
        self.data.contacts.append(contact)
        self.data.next_contact_id += 1
        self._autosave()
        return contact

    def update_contact(
        self,
        contact_id: int,
        name: str,
        phones: List[str],
        email: Optional[str],
        address: Optional[str],
        birthday: Optional[str],
        comment: str,
        favorite: bool,
    ) -> Contact:
        index = self._contact_index(contact_id)
        prepared_name = validate_required(name, "Name")

        if any(
            normalize_name(contact.name) == normalize_name(prepared_name) and contact.id != contact_id
            for contact in self.data.contacts
        ):
            raise ValueError(f"Contact already exists: {prepared_name}")

        prepared_phones = sorted(set(validate_phone(phone) for phone in phones if phone.strip()))
        prepared_email = validate_email(email) if email else None
        prepared_birthday = validate_birthday(birthday) if birthday else None

        contact = self.data.contacts[index]
        contact.name = prepared_name
        contact.phones = prepared_phones
        contact.email = prepared_email
        contact.address = address.strip() if address else None
        contact.birthday = prepared_birthday
        contact.comment = comment.strip()
        contact.favorite = bool(favorite)
        contact.updated_at = now_iso()

        self._autosave()
        return contact

    def toggle_contact_favorite(self, contact_id: int) -> Contact:
        contact = self.get_contact(contact_id)
        contact.favorite = not contact.favorite
        contact.updated_at = now_iso()
        self._autosave()
        return contact

    def delete_contact(self, contact_id: int) -> None:
        index = self._contact_index(contact_id)
        del self.data.contacts[index]
        self._autosave()

    def upcoming_birthdays(self, days_ahead: int) -> List[Dict[str, object]]:
        if days_ahead < 0:
            raise ValueError("Days must be >= 0")

        results: List[Dict[str, object]] = []
        for contact in self.data.contacts:
            next_date = next_birthday_date(contact.birthday)
            if next_date is None:
                continue
            delta = (next_date - datetime.now().date()).days
            if delta <= days_ahead:
                results.append(
                    {
                        "contact": contact,
                        "next_birthday": next_date.isoformat(),
                        "days_left": delta,
                    }
                )

        results.sort(key=lambda item: int(item["days_left"]))
        return results

    def list_notes(
        self,
        query: str = "",
        tag: str = "",
        filter_by: str = "all",
        sort_by: str = "updated",
    ) -> List[Note]:
        query_l = query.strip().lower()
        tag_l = tag.strip().lower()
        notes = list(self.data.notes)

        if query_l:
            notes = [
                note
                for note in notes
                if query_l in note.title.lower() or query_l in note.content.lower()
            ]

        if tag_l:
            notes = [note for note in notes if tag_l in note.tags]

        if filter_by == "pinned":
            notes = [note for note in notes if note.pinned]
        elif filter_by == "favorites":
            notes = [note for note in notes if note.favorite]

        if sort_by == "title":
            notes.sort(key=lambda item: item.title.lower())
        elif sort_by == "created":
            notes.sort(key=lambda item: self._safe_dt(item.created_at), reverse=True)
        else:
            notes.sort(key=lambda item: self._safe_dt(item.updated_at), reverse=True)

        return notes

    def add_note(
        self,
        title: str,
        content: str,
        tags: Optional[List[str]] = None,
        pinned: bool = False,
        favorite: bool = False,
        color_label: str = "default",
    ) -> Note:
        prepared_title = validate_required(title, "Title")
        prepared_content = validate_required(content, "Content")

        stamp = now_iso()
        note = Note(
            id=self.data.next_note_id,
            title=prepared_title,
            content=prepared_content,
            tags=normalize_tags(tags or []),
            pinned=bool(pinned),
            favorite=bool(favorite),
            color_label=color_label.strip() or "default",
            created_at=stamp,
            updated_at=stamp,
        )
        self.data.notes.append(note)
        self.data.next_note_id += 1
        self._autosave()
        return note

    def update_note(
        self,
        note_id: int,
        title: str,
        content: str,
        tags: List[str],
        pinned: bool,
        favorite: bool,
        color_label: str,
    ) -> Note:
        index = self._note_index(note_id)
        note = self.data.notes[index]

        note.title = validate_required(title, "Title")
        note.content = validate_required(content, "Content")
        note.tags = normalize_tags(tags)
        note.pinned = bool(pinned)
        note.favorite = bool(favorite)
        note.color_label = color_label.strip() or "default"
        note.updated_at = now_iso()

        self._autosave()
        return note

    def toggle_note_pinned(self, note_id: int) -> Note:
        note = self.get_note(note_id)
        note.pinned = not note.pinned
        note.updated_at = now_iso()
        self._autosave()
        return note

    def toggle_note_favorite(self, note_id: int) -> Note:
        note = self.get_note(note_id)
        note.favorite = not note.favorite
        note.updated_at = now_iso()
        self._autosave()
        return note

    def delete_note(self, note_id: int) -> None:
        index = self._note_index(note_id)
        del self.data.notes[index]
        self._autosave()

    def global_search(self, query: str) -> Dict[str, List[object]]:
        return {
            "contacts": self.list_contacts(query=query),
            "notes": self.list_notes(query=query),
        }

    def dashboard_summary(self) -> Dict[str, object]:
        favorite_contacts = [contact for contact in self.data.contacts if contact.favorite]
        pinned_notes = [note for note in self.data.notes if note.pinned]

        pinned_notes_sorted = sorted(
            pinned_notes,
            key=lambda item: self._safe_dt(item.updated_at),
            reverse=True,
        )

        recent_records: List[Dict[str, object]] = []
        for contact in self.data.contacts:
            recent_records.append(
                {
                    "type": "contact",
                    "id": contact.id,
                    "title": contact.name,
                    "updated_at": contact.updated_at,
                }
            )
        for note in self.data.notes:
            recent_records.append(
                {
                    "type": "note",
                    "id": note.id,
                    "title": note.title,
                    "updated_at": note.updated_at,
                }
            )

        recent_records.sort(key=lambda item: self._safe_dt(str(item["updated_at"])), reverse=True)

        return {
            "contacts_count": len(self.data.contacts),
            "notes_count": len(self.data.notes),
            "favorite_contacts_count": len(favorite_contacts),
            "pinned_notes_count": len(pinned_notes),
            "upcoming_birthdays": self.upcoming_birthdays(30)[:7],
            "pinned_notes": pinned_notes_sorted[:7],
            "recent_records": recent_records[:10],
        }

    def find_contact_by_name(self, name: str) -> Contact:
        key = normalize_name(name)
        for contact in self.data.contacts:
            if normalize_name(contact.name) == key:
                return contact
        raise ValueError(f"Contact not found: {name}")

    def edit_contact_by_name(
        self,
        name: str,
        new_name: Optional[str] = None,
        add_phones: Optional[List[str]] = None,
        remove_phones: Optional[List[str]] = None,
        set_email: Optional[str] = None,
        clear_email: bool = False,
        set_address: Optional[str] = None,
        clear_address: bool = False,
        set_birthday: Optional[str] = None,
        clear_birthday: bool = False,
        set_comment: Optional[str] = None,
        clear_comment: bool = False,
        favorite: Optional[bool] = None,
    ) -> Contact:
        contact = self.find_contact_by_name(name)
        phones = list(contact.phones)

        if add_phones:
            phones.extend(add_phones)
        if remove_phones:
            remove_set = {value.strip() for value in remove_phones if value.strip()}
            phones = [value for value in phones if value not in remove_set]

        email = contact.email
        if clear_email:
            email = None
        elif set_email is not None:
            email = set_email

        address = contact.address
        if clear_address:
            address = None
        elif set_address is not None:
            address = set_address

        birthday = contact.birthday
        if clear_birthday:
            birthday = None
        elif set_birthday is not None:
            birthday = set_birthday

        comment = contact.comment
        if clear_comment:
            comment = ""
        elif set_comment is not None:
            comment = set_comment

        return self.update_contact(
            contact_id=contact.id,
            name=new_name or contact.name,
            phones=phones,
            email=email,
            address=address,
            birthday=birthday,
            comment=comment,
            favorite=contact.favorite if favorite is None else favorite,
        )

    def delete_contact_by_name(self, name: str) -> None:
        self.delete_contact(self.find_contact_by_name(name).id)

    def search_contacts(self, query: str) -> List[Contact]:
        return self.list_contacts(query=query)

    def add_note_legacy(self, text: str, tags: Optional[List[str]] = None) -> Note:
        cleaned = validate_required(text, "Text")
        title = cleaned.splitlines()[0][:40]
        return self.add_note(title=title, content=cleaned, tags=tags)

    def edit_note_legacy(self, note_id: int, text: Optional[str] = None, tags: Optional[List[str]] = None) -> Note:
        note = self.get_note(note_id)
        return self.update_note(
            note_id=note_id,
            title=note.title,
            content=text if text is not None else note.content,
            tags=tags if tags is not None else note.tags,
            pinned=note.pinned,
            favorite=note.favorite,
            color_label=note.color_label,
        )

    def search_notes(self, query: Optional[str] = None, tag: Optional[str] = None) -> List[Note]:
        return self.list_notes(query=query or "", tag=tag or "")

    def sort_notes_by_tag(self, tag: str) -> List[Note]:
        tag_l = tag.strip().lower()
        with_tag = [note for note in self.data.notes if tag_l in note.tags]
        without_tag = [note for note in self.data.notes if tag_l not in note.tags]
        with_tag.sort(key=lambda item: self._safe_dt(item.updated_at), reverse=True)
        without_tag.sort(key=lambda item: self._safe_dt(item.updated_at), reverse=True)
        return with_tag + without_tag

    def export_json(self, destination: Path) -> None:
        self.storage.export_json(self.data, destination)

    def import_json(self, source: Path) -> None:
        self.data = self.storage.import_json(source)
        self._autosave()

    def create_backup(self) -> Path:
        return self.storage.create_backup(self.data, self.data_path)

    def set_language(self, language: str) -> None:
        if language not in {"en", "uk"}:
            raise ValueError("Unsupported language")
        self.settings.language = language
        self._persist_settings()

    def set_ui_density(self, density: str) -> None:
        if density not in {"compact", "normal"}:
            raise ValueError("Unsupported UI density")
        self.settings.ui_density = density
        self._persist_settings()

    def set_data_path(self, path: Path) -> None:
        resolved = path.expanduser()
        if resolved.suffix.lower() != ".json":
            raise ValueError("Data file should have .json extension")
        self.settings.data_path = str(resolved)
        self.data_path = resolved
        self._persist_settings()
        self._autosave()

    def get_data_path(self) -> Path:
        return self.data_path

    def get_data_folder(self) -> Path:
        return self.data_path.parent
