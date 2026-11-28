# devref — Developer Reference

**v7.1 · Quiet Terminal Refinement**

A lightweight, offline, local-first developer reference manager for Linux, built with Python, PyQt6 and SQLite. Store, organize, search and copy frequently used commands. devref never executes commands.

![devref v7.1 — Nord theme](screenshots/main-window-nord.png)

## Screenshots

| Catppuccin Mocha | Collapsed sidebar |
| --- | --- |
| ![Catppuccin Mocha main window](screenshots/main-window-catppuccin.png) | ![Collapsed sidebar](screenshots/collapsed-sidebar.png) |

| New command | Preferences |
| --- | --- |
| ![New command dialog](screenshots/command-editor.png) | ![Appearance preferences](screenshots/preferences.png) |

Actual desktop screenshots of devref v7.1.

## Features

- 118 built-in developer commands, custom commands and collections.
- Fuzzy search, favorites, copy history, command variables and multiline workflows.
- Collection management, archive, restore, undo and JSON import/export.
- Seven themes, adjustable fonts and density, collapsible sidebar.
- Dynamic KDE global shortcut reference and local SQLite backups.

## Platform compatibility

| Platform | Status |
| --- | --- |
| Arch Linux + KDE Plasma 6 + Wayland | Primary development target; v7.1 desktop rendering still requires validation |
| KDE Plasma on X11 / other Linux distributions | Expected to be adaptable, not tested |
| GNOME, XFCE and other Linux desktops | Core reference manager may run; KDE-specific keybindings and global shortcut integration are not guaranteed |
| Windows, macOS, Android, iOS | Not supported or tested by this release |

The application uses a native Qt desktop interface. The supplied installer is Linux-oriented and expects system Python at `/usr/bin/python3`. The KDE shortcut parser reads `${XDG_CONFIG_HOME:-$HOME/.config}/kglobalshortcutsrc`; if unavailable, the keybinding list is empty rather than requiring KDE to start the core application.

## Requirements (Arch Linux)

| Component | Purpose |
| --- | --- |
| Python 3.9+ (language-level minimum; use current Arch Python) | Runtime; exact minimum dependency combination not tested |
| `python-pyqt6` | Qt GUI bindings |
| `qt6-svg` | SVG interface icons |
| `qt6-wayland` | Native Wayland platform integration |
| Bash and standard Linux core utilities | Installer |
| `git` | Clone the source; unnecessary if downloading ZIP |
| `inter-font`, `ttf-jetbrains-mono` | Optional recommended fonts |

SQLite is provided by Python's standard library; no external database server, cloud service, API keys, Node.js or separate development tools are necessary. Git, Flutter, Go, Firebase CLI, ADB and similar tools are not needed to run devref; they are needed only if you choose to execute their commands elsewhere.

Install dependencies on an up-to-date Arch system:

```bash
sudo pacman -S --needed python python-pyqt6 qt6-svg qt6-wayland git
```

Optional fonts:

```bash
sudo pacman -S --needed inter-font ttf-jetbrains-mono
```

Check runtime:

```bash
/usr/bin/python3 -c "import sqlite3; from PyQt6.QtWidgets import QApplication; print('Dependencies OK')"
```

Package references: [PyQt6](https://archlinux.org/packages/extra/x86_64/python-pyqt6/), [Qt SVG](https://archlinux.org/packages/extra/x86_64/qt6-svg/), [Qt Wayland](https://archlinux.org/packages/extra/x86_64/qt6-wayland/).

## Fresh installation

```bash
git clone https://github.com/grizzApp/devref.git
cd devref
bash install.sh
```

Alternatively, download the repository using **Code → Download ZIP**, extract it and run `bash install.sh` inside the extracted directory.

Do not run the installer with sudo. It installs into the current user's home directory.

Launch:

```bash
~/.local/bin/kde-cheatsheet.py
```

Or run directly from the source directory without installing:

```bash
/usr/bin/python3 main.py
```

### Configure Super+H on KDE Plasma

Open **System Settings → Keyboard → Shortcuts** (the exact labels vary by Plasma version), add a command/application shortcut pointing to the full absolute path of your `~/.local/bin/kde-cheatsheet.py` launcher, then assign Meta+H (Super+H). Resolve any existing shortcut conflict first. The installer does not create or modify global keybindings. An existing binding using this launcher continues to work.

### Local storage

| Item | Default path |
| --- | --- |
| Installed app | `~/.local/share/devref/app-v7/` |
| SQLite library | `~/.local/share/devref/devref.db` |
| Database backups | `~/.local/share/devref/backups/` |
| Launcher | `~/.local/bin/kde-cheatsheet.py` |
| KDE shortcuts | `~/.config/kglobalshortcutsrc` |

The data and KDE config paths respect XDG_DATA_HOME and XDG_CONFIG_HOME respectively. The database and built-in library are initialized on first launch. Personal data is not part of this repository.

## Upgrade from v6 or v7.0

Close the existing devref window, obtain the new source, then run `bash install.sh` again. No uninstall is required. The installer creates a SQLite backup when a database exists, validates the staged Python source, retains previous application versions and backs up the old launcher before replacing it. Existing v6/v7 commands, favorites, history and preferences are retained.

## Troubleshooting

- **ModuleNotFoundError: PyQt6:** install the system package and check that you are using `/usr/bin/python3`, not a separate virtual environment.
- **Missing SVG icons:** check `qt6-svg`.
- **Qt platform plugin error on Wayland:** check `qt6-wayland` and run from a graphical desktop session. X11/XWayland fallback is not validated.
- **Super+H does nothing:** launch the script directly and check your KDE shortcut configuration.
- **No KDE shortcuts:** verify that `kglobalshortcutsrc` exists, then use Reload KDE or Ctrl+R.
- **Fonts differ from screenshots:** install the optional fonts, or choose available fonts in Preferences.

## Interface

- Quiet Terminal: charcoal Devref Classic, sage accent, restrained borders, text-first collections with muted counts. All seven themes remain available.
- Sidebar sections: Workspace, Library, Collections, Manage. Expanded collections are text-only; collapsed collections retain their custom color/icon and tooltips. Right-click for collection management.
- Wider command lists use aligned name and syntax columns (28% / 72% before padding); narrow layouts or large command fonts stack name and syntax. Favorites use a quiet marker; click the rightmost column or the detail favorite button to toggle.
- Search defaults to the current view; toggle Global or use Ctrl+K for library-wide search. Sorting remains available.
- Command details show Copy, favorite, actions menu and Fill variables only when applicable. The darker, read-only preview preserves literal multiline text with wrapping and scrolling. All commands remain selectable and copy-only. Edit/delete remain in the menu. Undo appears when available. Reload KDE is available in Keybindings, Preferences > General, or Ctrl+R.
- Preferences: General, Appearance, Sidebar, Shortcuts, Storage & Backup, About. Settings save automatically. All original customization and storage operations remain available.

## Keyboard navigation

Super+H (existing KDE binding), Ctrl+K/Ctrl+F global search, Ctrl+N add, Ctrl+E edit, Ctrl+D favorite, Ctrl+Z undo, Ctrl+B collapse, Ctrl+R reload KDE, Ctrl+1–9 original categories, arrows select, Enter copy, Escape close.

## Testing

Run from the extracted folder:

```sh
python -m unittest discover -s tests -v
python -m compileall -q .
bash -n install.sh
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -p 'test_ui.py' -v
```

The test suite uses temporary databases. 7.1 build verification: 11 tests passed and one Qt smoke test skipped (PyQt6 is not installed in the build environment). Installer shell syntax passed; the installer is unchanged from v7.0. Actual KDE/Wayland rendering, display scaling, theme visuals, dialog interactions, and the Super+H shortcut need verification on the target laptop. The approved mockup is a design reference, not a screenshot of running v7.

## Rollback

Close devref. To restore v6, run the original v6 installer again or restore its backed-up launcher (choose the backup corresponding to v6):

```sh
ls -lt ~/.local/bin/kde-cheatsheet.py.bak.*
cp -p ~/.local/bin/kde-cheatsheet.py.bak.YOUR_BACKUP ~/.local/bin/kde-cheatsheet.py
```

Replace `YOUR_BACKUP` with the actual suffix. Existing commands are shared by v6 and v7 because the schema is unchanged. The pre-v7 database backup is for disaster recovery; do not overwrite the live database merely to roll back the UI, as that would discard changes since the backup.


## Theme credits

Devref includes unofficial color palette adaptations of Catppuccin Mocha, Tokyo Night, Gruvbox Dark, Nord, Dracula and One Dark. Thanks to the original theme creators. See [third-party notices](THIRD_PARTY_NOTICES.md) for upstream sources and license details.

## License

devref is licensed under the [GNU General Public License, version 3 (GPL-3.0-only)](LICENSE).

You may use, study, modify and redistribute the software under the terms of the GPLv3. The software is provided without warranty. See [LICENSE](LICENSE) for the complete license terms.

PyQt6 is a separate dependency distributed under its own licensing terms.
