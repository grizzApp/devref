import tempfile, unittest, sqlite3, json
from pathlib import Path
from devref.core.database import Library

class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'library.db'; self.lib=Library(self.path)
    def tearDown(self):
        self.lib.db.close(); self.tmp.cleanup()
    def create(self,collection='Docker'):
        return self.lib.save(dict(collection=collection,name='List containers',command='docker ps',description='Example',tags='docker'))
    def test_seed(self):self.assertEqual(len(self.lib.commands()),118)
    def test_rename_preserves_activity(self):
        i=self.create(); self.lib.favorite(i,True); self.lib.copied(i); self.lib.rename_collection('Docker','docker'); self.lib.rename_collection('docker','Containers'); self.assertEqual(next(r['collection'] for r in self.lib.commands() if r['id']==i),'Containers'); self.assertTrue(self.lib.activity()[i]['favorite']); self.assertFalse(self.lib.db.execute('PRAGMA foreign_key_check').fetchall())
    def test_move_and_undo(self):
        i=self.create(); self.lib.favorite(i,True); self.lib.delete_collection('Docker',True); self.assertNotIn('Docker',self.lib.collections()); self.assertEqual(next(r['collection'] for r in self.lib.commands() if r['id']==i),'Uncategorized'); self.lib.undo(); self.assertIn('Docker',self.lib.collections()); self.assertTrue(self.lib.activity()[i]['favorite']); self.assertEqual(next(r['collection'] for r in self.lib.commands() if r['id']==i),'Docker')
    def test_delete_and_undo(self):
        i=self.create(); self.lib.favorite(i,True); self.lib.delete_collection('Docker',False); self.assertNotIn(i,self.lib.activity()); self.lib.undo(); self.assertTrue(self.lib.activity()[i]['favorite']); self.lib.delete(i); self.lib.undo(); self.assertTrue(any(r['id']==i for r in self.lib.commands()))
    def test_archive_duplicate_order_style(self):
        self.create(); self.lib.set_collection_style('Docker','#abcdef','◇'); self.lib.duplicate_collection('Docker','Containers'); self.assertEqual(self.lib.info('Containers')['icon'],'◇'); self.lib.archive_collection('Docker'); self.assertNotIn('Docker',self.lib.collections()); self.lib.archive_collection('Docker',False); names=self.lib.collections(); i=names.index('Docker'); self.lib.reorder('Docker',-1 if i else 1); self.assertNotEqual(names,self.lib.collections()); self.lib.db.close(); self.lib=Library(self.path); self.assertEqual(self.lib.info('Docker')['color'],'#abcdef')
    def test_export_backup(self):
        self.create(); p=self.path.parent/'docker.json'; self.lib.export(p,'Docker'); data=json.loads(p.read_text()); self.assertEqual(len(data['commands']),1); self.assertEqual(self.lib.import_file(p),(0,1)); b=self.lib.backup(self.path.parent/'backup.db'); db=sqlite3.connect(b); self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok'); db.close()
    def test_no_reseed(self):
        self.lib.delete_collection('Git',False); self.lib.db.close(); self.lib=Library(self.path); self.assertNotIn('Git',self.lib.collections())
    def test_protected_names(self):
        with self.assertRaises(ValueError):self.lib.add_collection('Keybindings')
    def test_migration(self):
        # Reconstruct the exact v4 collection schema with a real seeded data set.
        i=self.create(); self.lib.favorite(i,True); self.lib.set_setting('theme','Tokyo Night'); self.lib.db.close()
        with sqlite3.connect(self.path) as db:
            for col in ('archived','position','color','icon'):db.execute(f'ALTER TABLE collections DROP COLUMN {col}')
        self.lib=Library(self.path); self.assertEqual(len(self.lib.commands()),119); self.assertTrue(self.lib.activity()[i]['favorite']); self.assertEqual(self.lib.setting('theme'),'Tokyo Night'); self.assertEqual(len(list((self.path.parent/'backups').glob('pre-v5-*.db'))),1)

if __name__=='__main__':unittest.main()
