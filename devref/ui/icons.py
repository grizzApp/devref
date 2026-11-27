"""Small original SVG-style line icon set, rendered with Qt SVG image plugin."""
from functools import lru_cache
from PyQt6.QtGui import QIcon,QPixmap
from PyQt6.QtCore import QByteArray
PATHS={
 'terminal':'<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m7 9 3 3-3 3m6 0h4"/>',
 'library':'<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 8h8m-8 4h8m-8 4h5"/>',
 'layers':'<path d="m12 3 9 5-9 5-9-5 9-5Zm-9 9 9 5 9-5M3 16l9 5 9-5"/>',
 'star':'<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z"/>',
 'history':'<path d="M3 12a9 9 0 1 1 3 6.7M3 5v7h7m2-5v5l3 2"/>',
 'folder':'<path d="M3 6h7l2 2h9v12H3Z"/>',
 'keyboard':'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 9h1m3 0h1m3 0h1m3 0h.1M7 12h1m3 0h1m3 0h1m-8 4h10"/>',
 'archive':'<rect x="3" y="4" width="18" height="4" rx="1"/><path d="M5 8v12h14V8m-10 4h6"/>',
 'git':'<circle cx="6" cy="5" r="2"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M6 7v10m12-10c0 6-12 3-12 10"/>',
 'phone':'<rect x="6" y="3" width="12" height="18" rx="2"/><path d="M11 17h2"/>',
 'code':'<path d="m8 6-6 6 6 6m8-12 6 6-6 6m-2-15-4 18"/>',
 'flame':'<path d="M12 2c3 5 1 6 4 9 1-1 2-3 2-4 4 5 4 10 0 13-3 2-9 2-12-2-3-5 1-8 3-11 0 4 2 5 3 5 2-4 0-7 0-10Z"/>',
 'globe':'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
 'database':'<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 4 16 4 16 0V5M4 12c0 4 16 4 16 0"/>',
 'plus':'<path d="M12 5v14M5 12h14"/>',
 'panel':'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/>',
 'settings':'<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="3" fill="none"/><circle cx="15" cy="17" r="3" fill="none"/>',
 'search':'<circle cx="10" cy="10" r="6"/><path d="m15 15 5 5"/>',
 'copy':'<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V4H4v12h4"/>',
 'more':'<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>',
 'close':'<path d="m6 6 12 12M18 6 6 18"/>',
 'palette':'<path d="M12 3a9 9 0 1 0 0 18h1c2 0 2-2 1-3-2-3 3-2 4-2 6-2 2-13-6-13Z"/><circle cx="8" cy="9" r="1"/><circle cx="12" cy="6" r="1"/><circle cx="16" cy="9" r="1"/>',
 'info':'<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',
}
NAV_ICONS={'All commands':'layers','Favorites':'star','Recently copied':'history','My commands':'folder','Keybindings':'keyboard','Archived collections':'archive','Git':'git','Flutter':'phone','Go':'code','Linux':'terminal','Firebase / ADB':'flame','Web / API':'globe','SQL':'database'}
@lru_cache(maxsize=256)
def icon(name,color='#a6adc8',size=20):
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{size*2}" height="{size*2}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">{PATHS.get(name,PATHS["folder"])}</svg>'
    px=QPixmap(); px.loadFromData(QByteArray(svg.encode()),'SVG'); px.setDevicePixelRatio(2); return QIcon(px) if not px.isNull() else QIcon()
