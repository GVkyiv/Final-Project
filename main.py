from __future__ import annotations

import argparse
import cmd
import difflib
import json
import re
import shlex
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


PHONE_PATTERN = re.compile(r"^\+?[0-9\-\s\(\)]{7,20}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
DATE_FORMAT = "%Y-%m-%d"


def normalize_name(name: str) -> str:
    return " ".join(name.strip().split()).lower()


def parse_date(raw: str) -> date:
    try:
        return datetime.strptime(raw, DATE_FORMAT).date()
    except ValueError as exc:
        raise ValueError(f"Invalid date format: {raw}. Use YYYY-MM-DD.") from exc


def normalize_tags(raw_tags: List[str]) -> List[str]:
    tags: List[str] = []
    for token in raw_tags:
        parts = [t.strip().lower() for t in token.split(",")]
        tags.extend([t for t in parts if t])
    return sorted(set(tags))


@dataclass
class Contact:
    name: str
    phones: List[str] = field(default_factory=list)
    email: Optional[str] = None
    address: Optional[str] = None
    birthday: Optional[str] = None

    def validate(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("Contact name must not be empty.")

        for phone in self.phones:
            if not PHONE_PATTERN.fullmatch(phone):
                raise ValueError(f"Invalid phone number: {phone}")

        if self.email and not EMAIL_PATTERN.fullmatch(self.email):
            raise ValueError(f"Invalid email: {self.email}")

        if self.birthday:
            parse_date(self.birthday)

    def birthday_date(self) -> Optional[date]:
        if not self.birthday:
            return None
        return parse_date(self.birthday)


@dataclass
class Note:
    note_id: int
    text: str
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def validate(self) -> None:
        if not self.text or not self.text.strip():
            raise ValueError("Note text must not be empty.")
        self.tags = normalize_tags(self.tags)


class PersonalAssistant:
    def __init__(self) -> None:
        self.data_dir = Path.home() / ".personal_assistant"
        self.data_path = self.data_dir / "data.json"
        self.contacts: Dict[str, Contact] = {}
        self.notes: Dict[int, Note] = {}
        self.next_note_id = 1
        self.load()

    def load(self) -> None:
        if not self.data_path.exists():
            return
        raw = json.loads(self.data_path.read_text(encoding="utf-8"))
        self.contacts = {}
        for entry in raw.get("contacts", []):
            contact = Contact(**entry)
            self.contacts[normalize_name(contact.name)] = contact
        self.notes = {}
        for entry in raw.get("notes", []):
            note = Note(**entry)
            self.notes[note.note_id] = note
        self.next_note_id = max(raw.get("next_note_id", 1), max(self.notes.keys(), default=0) + 1)

    def save(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "contacts": [asdict(c) for c in sorted(self.contacts.values(), key=lambda c: c.name.lower())],
            "notes": [asdict(n) for n in sorted(self.notes.values(), key=lambda n: n.note_id)],
            "next_note_id": self.next_note_id,
        }
        self.data_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def add_contact(
        self,
        name: str,
        phones: Optional[List[str]] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        birthday: Optional[str] = None,
    ) -> Contact:
        key = normalize_name(name)
        if key in self.contacts:
            raise ValueError(f"Contact already exists: {name}")
        contact = Contact(
            name=name.strip(),
            phones=phones or [],
            email=email.strip() if email else None,
            address=address.strip() if address else None,
            birthday=birthday.strip() if birthday else None,
        )
        contact.validate()
        self.contacts[key] = contact
        self.save()
        return contact

    def list_contacts(self) -> List[Contact]:
        return sorted(self.contacts.values(), key=lambda c: c.name.lower())

    def find_contact(self, name: str) -> Contact:
        key = normalize_name(name)
        contact = self.contacts.get(key)
        if not contact:
            raise ValueError(f"Contact not found: {name}")
        return contact

    def delete_contact(self, name: str) -> None:
        key = normalize_name(name)
        if key not in self.contacts:
            raise ValueError(f"Contact not found: {name}")
        del self.contacts[key]
        self.save()

    def edit_contact(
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
    ) -> Contact:
        old_key = normalize_name(name)
        contact = self.contacts.get(old_key)
        if not contact:
            raise ValueError(f"Contact not found: {name}")

        if new_name:
            candidate_key = normalize_name(new_name)
            if candidate_key != old_key and candidate_key in self.contacts:
                raise ValueError(f"Contact already exists: {new_name}")
            contact.name = new_name.strip()

        if add_phones:
            contact.phones.extend(add_phones)
            contact.phones = sorted(set(contact.phones))
        if remove_phones:
            remove_set = set(remove_phones)
            contact.phones = [p for p in contact.phones if p not in remove_set]

        if clear_email:
            contact.email = None
        elif set_email is not None:
            contact.email = set_email.strip()

        if clear_address:
            contact.address = None
        elif set_address is not None:
            contact.address = set_address.strip()

        if clear_birthday:
            contact.birthday = None
        elif set_birthday is not None:
            contact.birthday = set_birthday.strip()

        contact.validate()

        new_key = normalize_name(contact.name)
        if new_key != old_key:
            del self.contacts[old_key]
        self.contacts[new_key] = contact
        self.save()
        return contact

    def search_contacts(self, query: str) -> List[Contact]:
        q = query.lower().strip()
        results: List[Contact] = []
        for contact in self.contacts.values():
            haystack = [
                contact.name.lower(),
                (contact.email or "").lower(),
                (contact.address or "").lower(),
                " ".join(contact.phones).lower(),
            ]
            if any(q in item for item in haystack):
                results.append(contact)
        return sorted(results, key=lambda c: c.name.lower())

    def upcoming_birthdays(self, within_days: int) -> List[Tuple[Contact, date]]:
        if within_days < 0:
            raise ValueError("Days must be >= 0.")
        today = date.today()
        upcoming: List[Tuple[Contact, date]] = []
        for contact in self.contacts.values():
            bday = contact.birthday_date()
            if not bday:
                continue
            next_year = today.year
            while True:
                try:
                    next_bday = bday.replace(year=next_year)
                    break
                except ValueError:
                    next_year += 1
            if next_bday < today:
                next_year += 1
                while True:
                    try:
                        next_bday = bday.replace(year=next_year)
                        break
                    except ValueError:
                        next_year += 1
            delta = (next_bday - today).days
            if delta <= within_days:
                upcoming.append((contact, next_bday))
        return sorted(upcoming, key=lambda item: item[1])

    def add_note(self, text: str, tags: Optional[List[str]] = None) -> Note:
        note = Note(note_id=self.next_note_id, text=text.strip(), tags=normalize_tags(tags or []))
        note.validate()
        self.notes[note.note_id] = note
        self.next_note_id += 1
        self.save()
        return note

    def list_notes(self) -> List[Note]:
        return sorted(self.notes.values(), key=lambda n: n.note_id)

    def find_note(self, note_id: int) -> Note:
        note = self.notes.get(note_id)
        if not note:
            raise ValueError(f"Note not found: {note_id}")
        return note

    def edit_note(self, note_id: int, text: Optional[str] = None, tags: Optional[List[str]] = None) -> Note:
        note = self.find_note(note_id)
        if text is not None:
            note.text = text.strip()
        if tags is not None:
            note.tags = normalize_tags(tags)
        note.validate()
        self.save()
        return note

    def delete_note(self, note_id: int) -> None:
        if note_id not in self.notes:
            raise ValueError(f"Note not found: {note_id}")
        del self.notes[note_id]
        self.save()

    def search_notes(self, query: Optional[str] = None, tag: Optional[str] = None) -> List[Note]:
        text_query = (query or "").lower().strip()
        tag_query = (tag or "").lower().strip()
        results: List[Note] = []
        for note in self.notes.values():
            text_ok = text_query in note.text.lower() if text_query else True
            tag_ok = tag_query in note.tags if tag_query else True
            if text_ok and tag_ok:
                results.append(note)
        return sorted(results, key=lambda n: n.note_id)

    def sort_notes_by_tag(self, tag: str) -> List[Note]:
        tag_l = tag.lower().strip()
        with_tag = [n for n in self.notes.values() if tag_l in n.tags]
        without_tag = [n for n in self.notes.values() if tag_l not in n.tags]
        return sorted(with_tag, key=lambda n: n.note_id) + sorted(without_tag, key=lambda n: n.note_id)


class AssistantShell(cmd.Cmd):
    intro = (
        "Personal Assistant CLI\n"
        "Type 'help' to see commands. Use quotes for values with spaces.\n"
    )
    prompt = "assistant> "

    def __init__(self, service: PersonalAssistant) -> None:
        super().__init__()
        self.service = service
        self.identchars += "-"
        self.commands = sorted(
            [
                "add-contact",
                "list-contacts",
                "search-contacts",
                "edit-contact",
                "delete-contact",
                "birthdays",
                "add-note",
                "list-notes",
                "search-notes",
                "edit-note",
                "delete-note",
                "sort-notes",
                "data-path",
                "help",
                "exit",
                "quit",
            ]
        )

    def parseline(self, line: str):  # type: ignore[override]
        cmd_name, arg, original = super().parseline(line)
        if cmd_name:
            cmd_name = cmd_name.replace("-", "_")
        return cmd_name, arg, original

    def default(self, line: str) -> None:
        token = line.strip().split(" ", 1)[0]
        hint = difflib.get_close_matches(token, self.commands, n=1, cutoff=0.5)
        if hint:
            print(f"Unknown command: {token}. Did you mean '{hint[0]}'?")
        else:
            print(f"Unknown command: {token}. Type 'help' for available commands.")

    @staticmethod
    def _split(arg: str) -> List[str]:
        return shlex.split(arg)

    @staticmethod
    def _format_contact(contact: Contact) -> str:
        return (
            f"Name: {contact.name} | "
            f"Phones: {', '.join(contact.phones) if contact.phones else '-'} | "
            f"Email: {contact.email or '-'} | "
            f"Address: {contact.address or '-'} | "
            f"Birthday: {contact.birthday or '-'}"
        )

    @staticmethod
    def _format_note(note: Note) -> str:
        return (
            f"ID: {note.note_id} | "
            f"Tags: {', '.join(note.tags) if note.tags else '-'} | "
            f"Created: {note.created_at}\n"
            f"Text: {note.text}"
        )

    @staticmethod
    def _run_parser(parser: argparse.ArgumentParser, tokens: List[str]) -> argparse.Namespace:
        try:
            return parser.parse_args(tokens)
        except SystemExit as exc:
            raise ValueError("Invalid command arguments.") from exc

    def do_data_path(self, arg: str) -> None:
        """Show file path where contacts and notes are stored."""
        print(self.service.data_path)

    def do_add_contact(self, arg: str) -> None:
        """add-contact --name "John Doe" [--phone "+123"] [--email x@y.com] [--address "..."] [--birthday YYYY-MM-DD]"""
        parser = argparse.ArgumentParser(prog="add-contact", add_help=False)
        parser.add_argument("--name", required=True)
        parser.add_argument("--phone", action="append", default=[])
        parser.add_argument("--email")
        parser.add_argument("--address")
        parser.add_argument("--birthday")
        try:
            args = self._run_parser(parser, self._split(arg))
            contact = self.service.add_contact(
                name=args.name,
                phones=args.phone,
                email=args.email,
                address=args.address,
                birthday=args.birthday,
            )
            print(f"Added contact: {contact.name}")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_list_contacts(self, arg: str) -> None:
        """list-contacts"""
        contacts = self.service.list_contacts()
        if not contacts:
            print("No contacts found.")
            return
        for idx, contact in enumerate(contacts, start=1):
            print(f"{idx}. {self._format_contact(contact)}")

    def do_search_contacts(self, arg: str) -> None:
        """search-contacts --query "john" """
        parser = argparse.ArgumentParser(prog="search-contacts", add_help=False)
        parser.add_argument("--query", required=True)
        try:
            args = self._run_parser(parser, self._split(arg))
            results = self.service.search_contacts(args.query)
            if not results:
                print("No contacts matched.")
                return
            for idx, contact in enumerate(results, start=1):
                print(f"{idx}. {self._format_contact(contact)}")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_edit_contact(self, arg: str) -> None:
        """edit-contact --name "John Doe" [--new-name "..."] [--add-phone "..."] [--remove-phone "..."] [--set-email "..."] [--clear-email] [--set-address "..."] [--clear-address] [--set-birthday YYYY-MM-DD] [--clear-birthday]"""
        parser = argparse.ArgumentParser(prog="edit-contact", add_help=False)
        parser.add_argument("--name", required=True)
        parser.add_argument("--new-name")
        parser.add_argument("--add-phone", action="append", default=[])
        parser.add_argument("--remove-phone", action="append", default=[])
        parser.add_argument("--set-email")
        parser.add_argument("--clear-email", action="store_true")
        parser.add_argument("--set-address")
        parser.add_argument("--clear-address", action="store_true")
        parser.add_argument("--set-birthday")
        parser.add_argument("--clear-birthday", action="store_true")
        try:
            args = self._run_parser(parser, self._split(arg))
            contact = self.service.edit_contact(
                name=args.name,
                new_name=args.new_name,
                add_phones=args.add_phone,
                remove_phones=args.remove_phone,
                set_email=args.set_email,
                clear_email=args.clear_email,
                set_address=args.set_address,
                clear_address=args.clear_address,
                set_birthday=args.set_birthday,
                clear_birthday=args.clear_birthday,
            )
            print(f"Updated contact: {self._format_contact(contact)}")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_delete_contact(self, arg: str) -> None:
        """delete-contact --name "John Doe" """
        parser = argparse.ArgumentParser(prog="delete-contact", add_help=False)
        parser.add_argument("--name", required=True)
        try:
            args = self._run_parser(parser, self._split(arg))
            self.service.delete_contact(args.name)
            print("Contact deleted.")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_birthdays(self, arg: str) -> None:
        """birthdays --days 7"""
        parser = argparse.ArgumentParser(prog="birthdays", add_help=False)
        parser.add_argument("--days", type=int, required=True)
        try:
            args = self._run_parser(parser, self._split(arg))
            results = self.service.upcoming_birthdays(args.days)
            if not results:
                print("No upcoming birthdays in this period.")
                return
            for idx, (contact, bday) in enumerate(results, start=1):
                print(f"{idx}. {contact.name} -> {bday.isoformat()}")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_add_note(self, arg: str) -> None:
        """add-note --text "..." [--tag work] [--tag urgent]"""
        parser = argparse.ArgumentParser(prog="add-note", add_help=False)
        parser.add_argument("--text", required=True)
        parser.add_argument("--tag", action="append", default=[])
        try:
            args = self._run_parser(parser, self._split(arg))
            note = self.service.add_note(args.text, tags=args.tag)
            print(f"Added note ID {note.note_id}")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_list_notes(self, arg: str) -> None:
        """list-notes"""
        notes = self.service.list_notes()
        if not notes:
            print("No notes found.")
            return
        for note in notes:
            print(self._format_note(note))
            print("-" * 60)

    def do_search_notes(self, arg: str) -> None:
        """search-notes [--query "..."] [--tag "..."]"""
        parser = argparse.ArgumentParser(prog="search-notes", add_help=False)
        parser.add_argument("--query")
        parser.add_argument("--tag")
        try:
            args = self._run_parser(parser, self._split(arg))
            if not args.query and not args.tag:
                raise ValueError("Provide at least --query or --tag.")
            notes = self.service.search_notes(query=args.query, tag=args.tag)
            if not notes:
                print("No notes matched.")
                return
            for note in notes:
                print(self._format_note(note))
                print("-" * 60)
        except Exception as exc:
            print(f"Error: {exc}")

    def do_edit_note(self, arg: str) -> None:
        """edit-note --id 1 [--text "..."] [--tag "..."] (replaces all tags if --tag is used)"""
        parser = argparse.ArgumentParser(prog="edit-note", add_help=False)
        parser.add_argument("--id", type=int, required=True)
        parser.add_argument("--text")
        parser.add_argument("--tag", action="append")
        try:
            args = self._run_parser(parser, self._split(arg))
            if args.text is None and args.tag is None:
                raise ValueError("Provide --text and/or --tag.")
            note = self.service.edit_note(note_id=args.id, text=args.text, tags=args.tag)
            print(f"Updated note {note.note_id}")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_delete_note(self, arg: str) -> None:
        """delete-note --id 1"""
        parser = argparse.ArgumentParser(prog="delete-note", add_help=False)
        parser.add_argument("--id", type=int, required=True)
        try:
            args = self._run_parser(parser, self._split(arg))
            self.service.delete_note(args.id)
            print("Note deleted.")
        except Exception as exc:
            print(f"Error: {exc}")

    def do_sort_notes(self, arg: str) -> None:
        """sort-notes --tag work (notes with this tag go first)"""
        parser = argparse.ArgumentParser(prog="sort-notes", add_help=False)
        parser.add_argument("--tag", required=True)
        try:
            args = self._run_parser(parser, self._split(arg))
            notes = self.service.sort_notes_by_tag(args.tag)
            if not notes:
                print("No notes found.")
                return
            for note in notes:
                print(self._format_note(note))
                print("-" * 60)
        except Exception as exc:
            print(f"Error: {exc}")

    def do_exit(self, arg: str) -> bool:
        """Exit program."""
        print("Bye.")
        return True

    def do_quit(self, arg: str) -> bool:
        """Exit program."""
        return self.do_exit(arg)

    def emptyline(self) -> None:
        pass


def main() -> None:
    service = PersonalAssistant()
    AssistantShell(service).cmdloop()


if __name__ == "__main__":
    main()
