#!/usr/bin/env python3
"""KDE global shortcut parser."""
import os
import re
import sys
from pathlib import Path

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'kglobalshortcutsrc'


def fields(value):
    # KConfig escapes separators and represents alternative shortcuts with tabs.
    parts = ['']
    i = 0
    while i < len(value):
        c = value[i]
        if c == '\\' and i + 1 < len(value):
            i += 1
            c = value[i]
            parts[-1] += {'t': '\t', 'n': '\n', 'r': '\r', 's': ' '}.get(c, c) if c in 'tnrs,\\' else '\\' + c
        elif c == ',' and len(parts) < 3:
            parts.append('')
        else:
            parts[-1] += c
        i += 1
    return parts


def read_shortcuts(path=CONFIG):
    groups = {}
    section = None
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        if line.startswith('[') and ']' in line:
            section = line[1:line.index(']')]
            groups.setdefault(section, {'name': section, 'rows': []})
        elif section and '=' in line and not line.startswith(('#', ';')):
            key, value = line.split('=', 1)
            if key == '_k_friendly_name':
                groups[section]['name'] = value or section
                continue
            if key.startswith('_'):
                # _launch is a real shortcut for application launchers.
                if key != '_launch':
                    continue
            values = fields(value)
            if len(values) != 3:
                continue
            active, _, title = values
            keys = [k.strip() for k in active.split('\t') if k.strip() and k.strip().lower() != 'none']
            if keys:
                title = title.strip() or (f"Launch {groups[section]['name']}" if key == '_launch' else key)
                groups[section]['rows'].append((title, '  /  '.join(keys)))
    rows = []
    for section, group in groups.items():
        for title, keys in group['rows']:
            if section == 'kwin':
                if re.search(r'desktop|overview|activity', title, re.I):
                    category = 'Virtual desktops'
                else:
                    category = 'Window management'
            elif section == 'plasmashell':
                category = 'Plasma desktop'
            else:
                category = group['name'].removesuffix('.desktop')
            rows.append((category, title, keys))
    return sorted(set(rows), key=lambda row: (row[0].casefold(), row[1].casefold(), row[2]))

