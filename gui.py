from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import List, Optional

from main import Contact, Note, PersonalAssistant


class PersonalAssistantGUI(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Personal Assistant")
        self.geometry("1100x720")
        self.minsize(980, 640)

        self.service = PersonalAssistant()
        self.visible_contacts: List[Contact] = []
        self.visible_notes: List[Note] = []

        self.status_var = tk.StringVar(value="Ready")
        self.data_path_var = tk.StringVar(value=f"Data file: {self.service.data_path}")

        self._build_ui()
        self.refresh_contacts()
        self.refresh_notes()
        self.show_upcoming_birthdays()

    def _build_ui(self) -> None:
        top = ttk.Frame(self, padding=10)
        top.pack(fill=tk.X)
        ttk.Label(top, textvariable=self.data_path_var).pack(anchor=tk.W)

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        contacts_tab = ttk.Frame(notebook, padding=10)
        notes_tab = ttk.Frame(notebook, padding=10)
        notebook.add(contacts_tab, text="Contacts")
        notebook.add(notes_tab, text="Notes")

        self._build_contacts_tab(contacts_tab)
        self._build_notes_tab(notes_tab)

        bottom = ttk.Frame(self, padding=(10, 0, 10, 10))
        bottom.pack(fill=tk.X)
        ttk.Label(bottom, textvariable=self.status_var).pack(anchor=tk.W)

    def _build_contacts_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        search_frame = ttk.LabelFrame(parent, text="Search Contacts", padding=10)
        search_frame.grid(row=0, column=0, sticky="ew")
        search_frame.columnconfigure(1, weight=1)
        ttk.Label(search_frame, text="Query").grid(row=0, column=0, sticky="w")
        self.contact_search_entry = ttk.Entry(search_frame)
        self.contact_search_entry.grid(row=0, column=1, sticky="ew", padx=8)
        ttk.Button(search_frame, text="Search", command=self.search_contacts).grid(row=0, column=2, padx=4)
        ttk.Button(search_frame, text="Reset", command=self.reset_contact_search).grid(row=0, column=3, padx=4)

        content = ttk.Frame(parent, padding=(0, 10, 0, 10))
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        list_frame = ttk.LabelFrame(content, text="Contacts", padding=10)
        list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.contacts_listbox = tk.Listbox(list_frame, exportselection=False)
        self.contacts_listbox.grid(row=0, column=0, sticky="nsew")
        self.contacts_listbox.bind("<<ListboxSelect>>", self.on_contact_select)

        contact_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.contacts_listbox.yview)
        contact_scroll.grid(row=0, column=1, sticky="ns")
        self.contacts_listbox.config(yscrollcommand=contact_scroll.set)

        list_buttons = ttk.Frame(list_frame)
        list_buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(list_buttons, text="Refresh", command=self.refresh_contacts).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(list_buttons, text="Delete Selected", command=self.delete_selected_contact).pack(side=tk.LEFT)

        form_frame = ttk.LabelFrame(content, text="Contact Details", padding=10)
        form_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        form_frame.columnconfigure(1, weight=1)

        ttk.Label(form_frame, text="Name").grid(row=0, column=0, sticky="w", pady=3)
        self.contact_name_entry = ttk.Entry(form_frame)
        self.contact_name_entry.grid(row=0, column=1, sticky="ew", pady=3)

        ttk.Label(form_frame, text="Phones (comma separated)").grid(row=1, column=0, sticky="w", pady=3)
        self.contact_phones_entry = ttk.Entry(form_frame)
        self.contact_phones_entry.grid(row=1, column=1, sticky="ew", pady=3)

        ttk.Label(form_frame, text="Email").grid(row=2, column=0, sticky="w", pady=3)
        self.contact_email_entry = ttk.Entry(form_frame)
        self.contact_email_entry.grid(row=2, column=1, sticky="ew", pady=3)

        ttk.Label(form_frame, text="Address").grid(row=3, column=0, sticky="w", pady=3)
        self.contact_address_entry = ttk.Entry(form_frame)
        self.contact_address_entry.grid(row=3, column=1, sticky="ew", pady=3)

        ttk.Label(form_frame, text="Birthday (YYYY-MM-DD)").grid(row=4, column=0, sticky="w", pady=3)
        self.contact_birthday_entry = ttk.Entry(form_frame)
        self.contact_birthday_entry.grid(row=4, column=1, sticky="ew", pady=3)

        contact_actions = ttk.Frame(form_frame)
        contact_actions.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(contact_actions, text="Add Contact", command=self.add_contact).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(contact_actions, text="Update Selected", command=self.update_selected_contact).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(contact_actions, text="Clear Form", command=self.clear_contact_form).pack(side=tk.LEFT)

        birthdays_frame = ttk.LabelFrame(parent, text="Upcoming Birthdays", padding=10)
        birthdays_frame.grid(row=2, column=0, sticky="nsew")
        birthdays_frame.columnconfigure(1, weight=1)
        birthdays_frame.rowconfigure(1, weight=1)
        ttk.Label(birthdays_frame, text="Days ahead").grid(row=0, column=0, sticky="w")
        self.birthday_days_var = tk.StringVar(value="30")
        ttk.Entry(birthdays_frame, textvariable=self.birthday_days_var, width=8).grid(row=0, column=1, sticky="w", padx=8)
        ttk.Button(birthdays_frame, text="Show", command=self.show_upcoming_birthdays).grid(row=0, column=2, sticky="w")

        self.birthdays_listbox = tk.Listbox(birthdays_frame, height=6)
        self.birthdays_listbox.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(10, 0))

    def _build_notes_tab(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(1, weight=1)

        search_frame = ttk.LabelFrame(parent, text="Search Notes", padding=10)
        search_frame.grid(row=0, column=0, sticky="ew")
        search_frame.columnconfigure(1, weight=1)
        search_frame.columnconfigure(3, weight=1)

        ttk.Label(search_frame, text="Text query").grid(row=0, column=0, sticky="w")
        self.note_search_text_entry = ttk.Entry(search_frame)
        self.note_search_text_entry.grid(row=0, column=1, sticky="ew", padx=(6, 10))

        ttk.Label(search_frame, text="Tag").grid(row=0, column=2, sticky="w")
        self.note_search_tag_entry = ttk.Entry(search_frame)
        self.note_search_tag_entry.grid(row=0, column=3, sticky="ew", padx=(6, 10))

        ttk.Button(search_frame, text="Search", command=self.search_notes).grid(row=0, column=4, padx=4)
        ttk.Button(search_frame, text="Reset", command=self.reset_note_search).grid(row=0, column=5, padx=4)

        ttk.Label(search_frame, text="Sort by tag").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.note_sort_tag_entry = ttk.Entry(search_frame)
        self.note_sort_tag_entry.grid(row=1, column=1, sticky="ew", padx=(6, 10), pady=(8, 0))
        ttk.Button(search_frame, text="Sort", command=self.sort_notes).grid(row=1, column=4, padx=4, pady=(8, 0))

        content = ttk.Frame(parent, padding=(0, 10, 0, 0))
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)
        content.rowconfigure(0, weight=1)

        list_frame = ttk.LabelFrame(content, text="Notes", padding=10)
        list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(0, weight=1)

        self.notes_listbox = tk.Listbox(list_frame, exportselection=False)
        self.notes_listbox.grid(row=0, column=0, sticky="nsew")
        self.notes_listbox.bind("<<ListboxSelect>>", self.on_note_select)

        note_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.notes_listbox.yview)
        note_scroll.grid(row=0, column=1, sticky="ns")
        self.notes_listbox.config(yscrollcommand=note_scroll.set)

        note_buttons = ttk.Frame(list_frame)
        note_buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(note_buttons, text="Refresh", command=self.refresh_notes).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(note_buttons, text="Delete Selected", command=self.delete_selected_note).pack(side=tk.LEFT)

        form_frame = ttk.LabelFrame(content, text="Note Details", padding=10)
        form_frame.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        form_frame.columnconfigure(1, weight=1)
        form_frame.rowconfigure(1, weight=1)

        ttk.Label(form_frame, text="ID").grid(row=0, column=0, sticky="w", pady=3)
        self.note_id_var = tk.StringVar(value="-")
        ttk.Label(form_frame, textvariable=self.note_id_var).grid(row=0, column=1, sticky="w", pady=3)

        ttk.Label(form_frame, text="Text").grid(row=1, column=0, sticky="nw", pady=3)
        self.note_text_widget = tk.Text(form_frame, height=12, wrap="word")
        self.note_text_widget.grid(row=1, column=1, sticky="nsew", pady=3)

        ttk.Label(form_frame, text="Tags (comma separated)").grid(row=2, column=0, sticky="w", pady=3)
        self.note_tags_entry = ttk.Entry(form_frame)
        self.note_tags_entry.grid(row=2, column=1, sticky="ew", pady=3)

        note_actions = ttk.Frame(form_frame)
        note_actions.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(note_actions, text="Add Note", command=self.add_note).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(note_actions, text="Update Selected", command=self.update_selected_note).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(note_actions, text="Clear Form", command=self.clear_note_form).pack(side=tk.LEFT)

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    @staticmethod
    def _parse_csv_values(raw: str) -> List[str]:
        parts = [p.strip() for p in raw.split(",")]
        return [p for p in parts if p]

    def _get_selected_contact(self) -> Optional[Contact]:
        selection = self.contacts_listbox.curselection()
        if not selection:
            return None
        return self.visible_contacts[selection[0]]

    def _get_selected_note(self) -> Optional[Note]:
        selection = self.notes_listbox.curselection()
        if not selection:
            return None
        return self.visible_notes[selection[0]]

    def refresh_contacts(self, contacts: Optional[List[Contact]] = None) -> None:
        if contacts is None:
            contacts = self.service.list_contacts()
        self.visible_contacts = contacts
        self.contacts_listbox.delete(0, tk.END)
        for contact in contacts:
            phones_text = ", ".join(contact.phones) if contact.phones else "-"
            self.contacts_listbox.insert(tk.END, f"{contact.name} | {contact.email or '-'} | {phones_text}")
        self.show_upcoming_birthdays()
        self.set_status(f"Contacts loaded: {len(contacts)}")

    def search_contacts(self) -> None:
        query = self.contact_search_entry.get().strip()
        if not query:
            self.refresh_contacts()
            return
        contacts = self.service.search_contacts(query)
        self.refresh_contacts(contacts)
        self.set_status(f"Contact search results: {len(contacts)}")

    def reset_contact_search(self) -> None:
        self.contact_search_entry.delete(0, tk.END)
        self.refresh_contacts()

    def clear_contact_form(self) -> None:
        self.contact_name_entry.delete(0, tk.END)
        self.contact_phones_entry.delete(0, tk.END)
        self.contact_email_entry.delete(0, tk.END)
        self.contact_address_entry.delete(0, tk.END)
        self.contact_birthday_entry.delete(0, tk.END)

    def on_contact_select(self, _event: tk.Event) -> None:
        contact = self._get_selected_contact()
        if contact is None:
            return
        self.clear_contact_form()
        self.contact_name_entry.insert(0, contact.name)
        self.contact_phones_entry.insert(0, ", ".join(contact.phones))
        if contact.email:
            self.contact_email_entry.insert(0, contact.email)
        if contact.address:
            self.contact_address_entry.insert(0, contact.address)
        if contact.birthday:
            self.contact_birthday_entry.insert(0, contact.birthday)

    def add_contact(self) -> None:
        try:
            name = self.contact_name_entry.get().strip()
            phones = self._parse_csv_values(self.contact_phones_entry.get())
            email = self.contact_email_entry.get().strip() or None
            address = self.contact_address_entry.get().strip() or None
            birthday = self.contact_birthday_entry.get().strip() or None
            self.service.add_contact(name=name, phones=phones, email=email, address=address, birthday=birthday)
            self.refresh_contacts()
            self.set_status(f"Contact added: {name}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def update_selected_contact(self) -> None:
        contact = self._get_selected_contact()
        if contact is None:
            messagebox.showinfo("Info", "Select a contact first.")
            return
        try:
            new_name = self.contact_name_entry.get().strip()
            new_phones = self._parse_csv_values(self.contact_phones_entry.get())
            old_phones = list(contact.phones)
            add_phones = [p for p in new_phones if p not in old_phones]
            remove_phones = [p for p in old_phones if p not in new_phones]

            email_raw = self.contact_email_entry.get().strip()
            address_raw = self.contact_address_entry.get().strip()
            birthday_raw = self.contact_birthday_entry.get().strip()

            self.service.edit_contact(
                name=contact.name,
                new_name=new_name,
                add_phones=add_phones,
                remove_phones=remove_phones,
                set_email=email_raw if email_raw else None,
                clear_email=not bool(email_raw),
                set_address=address_raw if address_raw else None,
                clear_address=not bool(address_raw),
                set_birthday=birthday_raw if birthday_raw else None,
                clear_birthday=not bool(birthday_raw),
            )
            self.refresh_contacts()
            self.set_status(f"Contact updated: {new_name}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def delete_selected_contact(self) -> None:
        contact = self._get_selected_contact()
        if contact is None:
            messagebox.showinfo("Info", "Select a contact first.")
            return
        if not messagebox.askyesno("Confirm", f"Delete contact '{contact.name}'?"):
            return
        try:
            self.service.delete_contact(contact.name)
            self.refresh_contacts()
            self.clear_contact_form()
            self.set_status(f"Contact deleted: {contact.name}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def show_upcoming_birthdays(self) -> None:
        self.birthdays_listbox.delete(0, tk.END)
        try:
            days = int(self.birthday_days_var.get().strip())
            results = self.service.upcoming_birthdays(days)
            if not results:
                self.birthdays_listbox.insert(tk.END, "No upcoming birthdays in this range.")
                return
            for contact, bday in results:
                self.birthdays_listbox.insert(tk.END, f"{contact.name} -> {bday.isoformat()}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def refresh_notes(self, notes: Optional[List[Note]] = None) -> None:
        if notes is None:
            notes = self.service.list_notes()
        self.visible_notes = notes
        self.notes_listbox.delete(0, tk.END)
        for note in notes:
            tag_text = ", ".join(note.tags) if note.tags else "-"
            preview = note.text.replace("\n", " ").strip()
            if len(preview) > 45:
                preview = f"{preview[:45]}..."
            self.notes_listbox.insert(tk.END, f"#{note.note_id} | [{tag_text}] | {preview}")
        self.set_status(f"Notes loaded: {len(notes)}")

    def clear_note_form(self) -> None:
        self.note_id_var.set("-")
        self.note_text_widget.delete("1.0", tk.END)
        self.note_tags_entry.delete(0, tk.END)

    def on_note_select(self, _event: tk.Event) -> None:
        note = self._get_selected_note()
        if note is None:
            return
        self.clear_note_form()
        self.note_id_var.set(str(note.note_id))
        self.note_text_widget.insert("1.0", note.text)
        self.note_tags_entry.insert(0, ", ".join(note.tags))

    def add_note(self) -> None:
        try:
            text = self.note_text_widget.get("1.0", tk.END).strip()
            tags = self._parse_csv_values(self.note_tags_entry.get())
            note = self.service.add_note(text=text, tags=tags)
            self.refresh_notes()
            self.set_status(f"Note added: {note.note_id}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def update_selected_note(self) -> None:
        note = self._get_selected_note()
        if note is None:
            messagebox.showinfo("Info", "Select a note first.")
            return
        try:
            text = self.note_text_widget.get("1.0", tk.END).strip()
            tags = self._parse_csv_values(self.note_tags_entry.get())
            updated = self.service.edit_note(note_id=note.note_id, text=text, tags=tags)
            self.refresh_notes()
            self.set_status(f"Note updated: {updated.note_id}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def delete_selected_note(self) -> None:
        note = self._get_selected_note()
        if note is None:
            messagebox.showinfo("Info", "Select a note first.")
            return
        if not messagebox.askyesno("Confirm", f"Delete note #{note.note_id}?"):
            return
        try:
            self.service.delete_note(note.note_id)
            self.refresh_notes()
            self.clear_note_form()
            self.set_status(f"Note deleted: {note.note_id}")
        except Exception as exc:
            messagebox.showerror("Error", str(exc))
            self.set_status(f"Error: {exc}")

    def search_notes(self) -> None:
        query = self.note_search_text_entry.get().strip()
        tag = self.note_search_tag_entry.get().strip()
        if not query and not tag:
            self.refresh_notes()
            return
        notes = self.service.search_notes(query=query or None, tag=tag or None)
        self.refresh_notes(notes)
        self.set_status(f"Note search results: {len(notes)}")

    def reset_note_search(self) -> None:
        self.note_search_text_entry.delete(0, tk.END)
        self.note_search_tag_entry.delete(0, tk.END)
        self.refresh_notes()

    def sort_notes(self) -> None:
        tag = self.note_sort_tag_entry.get().strip()
        if not tag:
            messagebox.showinfo("Info", "Enter tag for sorting.")
            return
        notes = self.service.sort_notes_by_tag(tag)
        self.refresh_notes(notes)
        self.set_status(f"Notes sorted by tag: {tag}")


def main() -> None:
    app = PersonalAssistantGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
