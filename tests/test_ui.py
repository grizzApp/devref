"""Optional Qt smoke tests: QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v."""
import os
import tempfile
import unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
try:
    from PyQt6.QtWidgets import QApplication
except ImportError:
    QApplication=None
else:
    from devref.ui.main_window import MainWindow,Editor,ROLE,NAV_META
    from PyQt6.QtCore import QTimer
    from PyQt6.QtWidgets import QListWidget, QDialog, QComboBox, QDialogButtonBox, QLineEdit, QPushButton
from devref.core.database import Library

@unittest.skipIf(QApplication is None,'PyQt6 is not installed')
class QtSmokeTest(unittest.TestCase):
    def test_navigation_and_library(self):
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            lib=Library(Path(tmp)/'test.db')
            try:
                window=MainWindow(app,lib); window.resize(1120,790); window.show(); app.processEvents()
                self.assertEqual(window.nav.item(0).data(NAV_META)['header'],'LIBRARY')
                window.select('Git'); self.assertEqual(window.active,'Git'); self.assertIsNotNone(window.selected); self.assertEqual(window.rail.width(),220); self.assertTrue(window.tree.isHeaderHidden())
                window.toggle_sidebar(); self.assertEqual(window.rail.width(),58); self.assertTrue(window.nav.item(0).isHidden()); window.toggle_sidebar()
                window.search.setText('git status'); app.processEvents(); self.assertIsNotNone(window.selected)
                self.assertIsInstance(window.global_search,QPushButton); self.assertTrue(window.global_search.isCheckable()); self.assertEqual(window.global_search.height(),window.search.height()); self.assertEqual(window.sort.height(),window.search.height())
                window.focus_search(); self.assertTrue(window.global_search.isChecked()); self.assertEqual(window.preview.toPlainText(),window.selected['command']); self.assertTrue(window.preview.isReadOnly())
                editor=Editor(window,lib.collections()); editor.show(); app.processEvents()
                command=editor.widgets['command']; description=editor.widgets['description']; self.assertGreaterEqual(description.y()-command.geometry().bottom()-1,10); self.assertLess(description.height(),command.height())
                self.assertEqual(editor.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).objectName(),'primary'); editor.close()
                window.copy(); self.assertEqual(app.clipboard().text(),window.selected['command']); window.toggle_fav()
                window.apply_theme('Tokyo Night'); window.search.clear(); app.processEvents(); window.grab();
                def check_preferences():
                    dialog=app.activeModalWidget()
                    if isinstance(dialog,QDialog):
                        nav=dialog.findChild(QListWidget,'prefsNav'); self.pref_pages=[nav.item(i).text() for i in range(nav.count())] if nav else []; size=dialog.findChild(QComboBox,'commandFontSize'); self.font_sizes=[size.itemText(i) for i in range(size.count())] if size else []; size.setCurrentText('14') if size else None; dialog.accept()
                QTimer.singleShot(50,check_preferences); window.settings(); self.assertEqual(self.pref_pages,['General','Appearance','Sidebar','Shortcuts','Storage & Backup','About']); self.assertEqual(self.font_sizes,[str(n) for n in range(8,19)]); self.assertEqual(lib.setting('command_size','10'),'14'); window.close(); app.processEvents()
            finally:lib.db.close()
