#!/usr/bin/env bash
set -euo pipefail
src="$(cd -- "$(dirname -- "$0")" && pwd)"
base="${XDG_DATA_HOME:-$HOME/.local/share}/devref"
app="$base/app-v7"
launcher="$HOME/.local/bin/kde-cheatsheet.py"
/usr/bin/python3 -c 'from PyQt6.QtWidgets import QApplication' || { echo 'Install dependency: sudo pacman -S --needed python-pyqt6'; exit 1; }
mkdir -p "$base" "$(dirname "$launcher")"
# A consistent, read-only snapshot of the current library, including committed WAL data.
if [[ -f "$base/devref.db" ]]; then
  /usr/bin/python3 - "$base/devref.db" <<'PY'
import sqlite3,sys,os,tempfile
from pathlib import Path
from datetime import datetime
source=Path(sys.argv[1]).resolve(); folder=source.parent/'backups'; folder.mkdir(exist_ok=True)
target=folder/f'pre-v7-{datetime.now():%Y%m%d-%H%M%S-%f}.db'
fd,tmp=tempfile.mkstemp(dir=folder,suffix='.db'); os.close(fd)
try:
    with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as a, sqlite3.connect(tmp) as b:
        a.backup(b)
        if b.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise RuntimeError('Backup failed integrity check')
    os.replace(tmp,target)
    print(f'Database backup: {target}')
finally:
    if os.path.exists(tmp): os.unlink(tmp)
PY
fi
stage="$(mktemp -d "$base/.app-v7.XXXXXXXX")"
trap 'rm -rf -- "$stage"' EXIT
cp -R "$src/devref" "$stage/"
cp "$src/main.py" "$stage/main.py"
# Validate staged files before touching the installed launcher.
/usr/bin/python3 -m compileall -q "$stage"
if [[ -e "$launcher" ]]; then
  backup="$launcher.bak.$(date +%Y%m%d-%H%M%S).$$"
  cp -p -- "$launcher" "$backup"
  echo "Launcher backup: $backup"
fi
if [[ -e "$app" ]]; then
  previous="$app.bak.$(date +%Y%m%d-%H%M%S).$$"
  mv -- "$app" "$previous"
  if ! mv -- "$stage" "$app"; then mv -- "$previous" "$app"; exit 1; fi
else
  mv -- "$stage" "$app"
fi
# Keep the exact path used by the existing KDE shortcut.
/usr/bin/python3 - "$launcher" "$app/main.py" <<'PY'
import os,sys,tempfile
from pathlib import Path
p=Path(sys.argv[1]); main=sys.argv[2]
fd,tmp=tempfile.mkstemp(dir=p.parent,prefix='.devref-launcher-')
try:
    with os.fdopen(fd,'w') as f:
        f.write('#!/usr/bin/env python3\nimport os\nimport sys\nos.execv("/usr/bin/python3", ["/usr/bin/python3", '+repr(main)+'] + sys.argv[1:])\n')
    os.chmod(tmp,0o755); os.replace(tmp,p)
finally:
    if os.path.exists(tmp): os.unlink(tmp)
PY
echo "Installed: $launcher"
echo "Data: $base/devref.db (created on first launch if absent)"
echo 'Open with Super+H or ~/.local/bin/kde-cheatsheet.py'
