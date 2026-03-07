# Personal Assistant

Desktop and CLI application for contacts and notes management.

## AI Maintainer Guide

For fast onboarding in future AI-assisted sessions, read:

- `AI_MAINTAINER_GUIDE.md`


## Implemented features

- Contacts: add, list, search, edit, delete.
- Contact fields: name, phones, email, address, birthday.
- Validation for phone and email on create/edit.
- Upcoming birthdays for the next N days.
- Notes: add, list, search, edit, delete.
- Notes tags: add tags, search by tag, sort notes by tag.
- Data persistence on disk in user home directory.
- Smart command hint for unknown CLI commands.

## Run from source

### GUI (recommended)

```powershell
python gui.py
```

### CLI

```powershell
python main.py
```

If `python` is not in PATH, use an explicit interpreter path, for example:

```powershell
& "C:\Users\User\AppData\Local\Python\bin\python.exe" gui.py
```

## Data storage

Data is stored in:

- `~/.personal_assistant/data.json`

In CLI mode you can print the path with:

```text
data-path
```

## Build EXE (PyInstaller)

1. Install PyInstaller:

```powershell
python -m pip install --upgrade pyinstaller
```

2. Build GUI EXE (one-folder):

```powershell
python -m PyInstaller --noconfirm --clean --windowed --name PersonalAssistant gui.py
```

Result:

- `dist\PersonalAssistant\PersonalAssistant.exe`

Important workflow rules:
- After any code change, always attempt EXE rebuild immediately.
- Always build test output to `dist_temp`.
- Only after user confirmation, promote test build from `dist_temp` to release `dist`.
- Before replacing release build, create backup of previous release folder in `dist`.

Recommended safe build command (same drive as source):

```powershell
python -m PyInstaller --noconfirm --windowed --name PersonalAssistant --distpath ".\dist_temp" --workpath ".\build_temp" --specpath "." gui.py
```

Promotion command (after user confirms test build):

```powershell
$ts = Get-Date -Format "yyyyMMdd_HHmmss"
if (Test-Path ".\dist\PersonalAssistant") { Move-Item ".\dist\PersonalAssistant" ".\dist\PersonalAssistant_backup_$ts" }
Copy-Item ".\dist_temp\PersonalAssistant" ".\dist\PersonalAssistant" -Recurse -Force
```

Optional one-file build:

```powershell
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PersonalAssistant gui.py
```

## Build installer (Setup.exe)

Use Inno Setup to create an installable package.

1. Install Inno Setup.
2. Open `installer.iss` from this repository.
3. Build the installer in Inno Setup.

Result:

- `Output\PersonalAssistantSetup.exe`

## Command examples (CLI)

### Contacts

```text
add-contact --name "John Doe" --phone "+44 7700 900123" --email "john@example.com" --address "London" --birthday "1991-05-20"
list-contacts
search-contacts --query "john"
edit-contact --name "John Doe" --add-phone "+44 7700 900124"
edit-contact --name "John Doe" --set-email "john.doe@example.com"
delete-contact --name "John Doe"
birthdays --days 14
```

### Notes

```text
add-note --text "Buy milk and eggs" --tag personal --tag shopping
list-notes
search-notes --query "milk"
search-notes --tag shopping
edit-note --id 1 --text "Buy milk, eggs, and coffee"
edit-note --id 1 --tag personal --tag errands
delete-note --id 1
sort-notes --tag errands
```



