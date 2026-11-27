# Changelog

## 7.1 — Quiet Terminal polish

- 28% name / 72% syntax split in wide command rows (before internal padding); adaptive stacking retained.
- Read-only, selectable, scrollable code block, with darker theme-derived background and clearer details spacing.
- Checkable Global search pill, aligned with search and sort controls. Archive search stays scoped; Ctrl+K can return to global search.
- Command editor: 12 px form row spacing, four-line monospace workflow, two-line description, accent Save.
- Preferences: 8–18 pt dropdown, same persistent setting and live preview.
- New collection: wider dialog and accent Create action. Softer hover than selection.
- No schema, seed, launcher path or dependency changes. GUI smoke test remains optional and unverified in the build environment.

## 7.0 — Quiet Terminal

### Interface
- Revised Devref Classic color palette, restrained accent and neutral command syntax.
- Removed branding icon and visible version badge; version remains in About.
- Added explicit Workspace heading, simplified expanded collection rows, quieter counters and selection indicators; custom styles remain in collapsed mode.
- Flat command list with adaptive single-line or stacked rendering, quieter favorite markers and section headings.
- Clear collection-scoped search by default, preserved Ctrl+K global search and sorting.
- Flattened detail area, prioritized Copy, retained conditional variable controls and overflow operations.
- Text-only six-page Preferences navigation, simplified appearance form and font preview.
- Reduced footer clutter, moved Reload KDE to Keybindings and General, show Undo only when available.

### Compatibility
- Preserved v6 database module and 118-command seed byte-for-byte.
- Preserved seven themes, collection management, CRUD, history, favorites, archive, custom styles, import/export, backup and shortcut handling.
- Installer keeps the v6 application, snapshots the existing SQLite library and backs up the launcher before upgrading.
- Added theme token and preference persistence regression tests; expanded optional Qt smoke test.

### Validation limits
- Qt/Wayland rendering is not verified in the build environment; actual desktop QA remains necessary.
