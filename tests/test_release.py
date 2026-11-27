import tempfile
import unittest
from pathlib import Path
from devref.core.database import Library
from devref.core.theme import THEMES, palette, stylesheet

class ReleaseTests(unittest.TestCase):
    def test_all_themes_have_complete_tokens(self):
        self.assertEqual(len(THEMES),7)
        for name in THEMES:
            with self.subTest(theme=name):
                p=palette(name)
                self.assertIn('code',p)
                self.assertIn('codeblock',p)
                brightness=lambda c:sum(int(c[i:i+2],16) for i in (1,3,5))
                self.assertLess(brightness(p['codeblock']),min(brightness(p['bg']),brightness(p['surface'])))
                self.assertIn(p['codeblock'],stylesheet(p))
                self.assertNotIn('$',stylesheet(p))
        self.assertEqual(palette('Devref Classic')['bg'],'#141619')

    def test_reopen_preserves_user_data_and_preferences(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'devref.db'; lib=Library(path)
            ident=lib.save(dict(collection='Personal scripts',name='Custom',command='echo <name>'))
            lib.favorite(ident,True); lib.copied(ident)
            lib.set_collection_style('Personal scripts','#abcdef','code')
            lib.archive_collection('Personal scripts')
            for k,v in {'theme':'Nord','ui_font':'JetBrains Mono','density':'Compact','sidebar_collapsed':'1','command_size':'14','window_size':'1000,650'}.items():lib.set_setting(k,v)
            before=list(lib.db.iterdump()); lib.db.close()
            lib=Library(path)
            try:
                self.assertEqual(before,list(lib.db.iterdump()))
                self.assertEqual(len(lib.commands()),119)
                self.assertEqual(lib.db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
            finally:lib.db.close()
