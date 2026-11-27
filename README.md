# devref — Developer Reference

A lightweight, offline, local-first developer reference manager for Linux, built with Python, PyQt6, and SQLite.

**Current version:** 7.1 — Quiet Terminal Refinement

> Repository setup in progress. The v7.1 source package has been prepared but has not yet been imported into this repository.

## Features

- Search, organize, edit and copy developer commands without executing them.
- Custom collections, favorites, recently copied commands, fuzzy search and undo.
- Multiline commands and variable substitution.
- Dynamic KDE global keybinding reference.
- Seven themes, customizable fonts, density and persistent preferences.
- Local SQLite storage, JSON import/export and database backup.
- Text-first Quiet Terminal interface.

## Target environment

- Arch Linux, KDE Plasma 6, Wayland
- Python 3, PyQt6, SQLite
- Optional fonts: Inter and JetBrains Mono

## Installation (once the source is imported)

```sh
sudo pacman -S --needed python-pyqt6
git clone https://github.com/grizzApp/devref.git
cd devref
bash install.sh
```

The installer retains existing local data and backs up the database and launcher during upgrades. To open the application, run `~/.local/bin/kde-cheatsheet.py` or configure the KDE shortcut Super+H to invoke it.

## Validation

The v7.1 build reported 11 passing tests and one skipped Qt smoke test. Actual KDE/Wayland rendering was not verified in the build environment. Commands are copied, never executed by the application.

## License

No open-source license has been selected yet.
