"""Persistent local library. No command execution or network access."""
import json
import os
import sqlite3
import uuid
import hashlib
import time
from datetime import datetime
from pathlib import Path

DATA = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'devref'
SEED = Path(__file__).resolve().parents[1]/'data/seed.json'
RESERVED = {'all commands', 'favorites', 'recently copied', 'my commands', 'keybindings', 'archived collections'}
FIELDS = ('collection','group','name','command','description','tags')

def normalize(entry):
    if not isinstance(entry, dict): raise ValueError('Invalid command object.')
    e = {}
    for k in FIELDS:
        val = entry.get(k, '')
        if k == 'tags' and isinstance(val,list): val = ', '.join(map(str,val))
        if not isinstance(val,str): raise ValueError(f'{k} must be text.')
        e[k] = val.strip()
    if not all(e[k] for k in ('collection','name','command')): raise ValueError('Collection, name and command are required.')
    if e['collection'].casefold() in RESERVED: raise ValueError('Reserved collection name.')
    e['group'] = e['group'] or 'General'
    return e

class Library:
    def __init__(self, path=DATA/'devref.db'):
        path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        self.db=sqlite3.connect(path,timeout=5); self.db.row_factory=sqlite3.Row
        self.db.execute('PRAGMA foreign_keys=ON')
        self.path=path
        self.undo_record=None
        old=self.db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='collections'").fetchone()
        if old and 'archived' not in {r[1] for r in self.db.execute('PRAGMA table_info(collections)')}:
            self.backup(path.parent/'backups'/f'pre-v5-{datetime.now():%Y%m%d-%H%M%S-%f}.db')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS collections(name TEXT PRIMARY KEY COLLATE NOCASE, builtin INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS commands(id TEXT PRIMARY KEY, collection TEXT NOT NULL REFERENCES collections(name) ON UPDATE CASCADE, "group" TEXT NOT NULL, name TEXT NOT NULL, command TEXT NOT NULL, description TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '', builtin INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS activity(id TEXT PRIMARY KEY, favorite INTEGER NOT NULL DEFAULT 0, copied REAL NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        ''')
        with self.db:
            cols={r[1] for r in self.db.execute('PRAGMA table_info(collections)')}
            for key,definition in [('archived','INTEGER NOT NULL DEFAULT 0'),('position','INTEGER NOT NULL DEFAULT 0'),('color',"TEXT NOT NULL DEFAULT ''"),('icon',"TEXT NOT NULL DEFAULT ''")]:
                if key not in cols: self.db.execute(f'ALTER TABLE collections ADD COLUMN {key} {definition}')
        if self.setting('seeded') != '1':
            with self.db:
                for raw in json.loads(SEED.read_text()):
                    e=normalize(raw); ident='seed:'+hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest()[:24]
                    self._collection(e['collection'],1); self._insert(ident,e,1)
                self.db.execute("INSERT OR REPLACE INTO settings VALUES('seeded','1')")
    def _collection(self,name,builtin=0):
        name=name.strip()
        if not name or name.casefold() in RESERVED: raise ValueError('Choose a non-reserved collection name.')
        self.db.execute('INSERT OR IGNORE INTO collections(name,builtin) VALUES(?,?)',(name,builtin))
        return self.db.execute('SELECT name FROM collections WHERE name=?',(name,)).fetchone()[0]
    def add_collection(self,name):
        with self.db: return self._collection(name)
    def collection_info(self, archived=False):
        return [dict(r) for r in self.db.execute('SELECT * FROM collections WHERE archived=? ORDER BY position,builtin DESC,name COLLATE NOCASE',(int(archived),))]
    def collections(self): return [r['name'] for r in self.collection_info()]
    def info(self,name):
        row=self.db.execute('SELECT * FROM collections WHERE name=?',(name,)).fetchone()
        if row is None: raise ValueError('Collection not found.')
        return dict(row)
    def rename_collection(self,old,new):
        new=new.strip(); self.info(old)
        if not new or new.casefold() in RESERVED: raise ValueError('Invalid collection name.')
        if new.casefold()!=old.casefold() and self.db.execute('SELECT 1 FROM collections WHERE name=?',(new,)).fetchone(): raise ValueError('Collection already exists.')
        with self.db:
            # SQLite NOCASE foreign keys do not cascade case-only changes.
            temp='rename-'+uuid.uuid4().hex
            self.db.execute('UPDATE collections SET name=? WHERE name=?',(temp,old))
            self.db.execute('UPDATE collections SET name=? WHERE name=?',(new,temp))
        return new
    def set_collection_style(self,name,color,icon):
        import re
        self.info(name)
        if color and not re.fullmatch(r'#[0-9a-fA-F]{6}',color): raise ValueError('Invalid color.')
        with self.db: self.db.execute('UPDATE collections SET color=?,icon=? WHERE name=?',(color,icon[:12],name))
    def archive_collection(self,name,archived=True):
        self.info(name)
        with self.db: self.db.execute('UPDATE collections SET archived=? WHERE name=?',(int(archived),name))
    def reorder(self,name,offset):
        names=self.collections(); i=names.index(name); j=i+offset
        if not 0<=j<len(names):return
        names[i],names[j]=names[j],names[i]
        with self.db: self.db.executemany('UPDATE collections SET position=? WHERE name=?',[(i,n) for i,n in enumerate(names)])
    def duplicate_collection(self,name,new):
        src=self.info(name); new=new.strip()
        if self.db.execute('SELECT 1 FROM collections WHERE name=?',(new,)).fetchone():raise ValueError('Collection already exists.')
        with self.db:
            new=self._collection(new)
            self.db.execute('UPDATE collections SET color=?,icon=? WHERE name=?',(src['color'],src['icon'],new))
            for r in self.commands():
                if r['collection']==src['name']:
                    r['collection']=new; self._insert('user:'+uuid.uuid4().hex,r)
        return new
    def delete_collection(self,name,move=True):
        info=self.info(name); name=info['name']
        if move and name.casefold()=='uncategorized':raise ValueError('Uncategorized cannot be moved to itself.')
        rows=[r for r in self.commands() if r['collection']==name]; activity=self.activity()
        with self.db:
            if move and rows:
                dest=self._collection('Uncategorized'); self.db.execute('UPDATE collections SET archived=0 WHERE name=?',(dest,)); self.db.execute('UPDATE commands SET collection=? WHERE collection=?',(dest,name))
            else:
                self.db.executemany('DELETE FROM activity WHERE id=?',[(r['id'],) for r in rows]); self.db.execute('DELETE FROM commands WHERE collection=?',(name,))
            self.db.execute('DELETE FROM collections WHERE name=?',(name,))
        self.undo_record=('collection',info,rows,{r['id']:activity[r['id']] for r in rows if r['id'] in activity},move)
    def undo(self):
        if not self.undo_record:raise ValueError('Nothing to undo.')
        kind,info,rows,activity,move=self.undo_record
        with self.db:
            if kind=='collection':
                if self.db.execute('SELECT 1 FROM collections WHERE name=?',(info['name'],)).fetchone():raise ValueError('Collection name already in use.')
                self.db.execute('INSERT INTO collections(name,builtin,archived,position,color,icon) VALUES(?,?,?,?,?,?)',tuple(info[k] for k in ('name','builtin','archived','position','color','icon')))
            else:self._collection(rows[0]['collection'])
            for r in rows:
                if move:
                    self.db.execute('UPDATE commands SET collection=? WHERE id=? AND collection=?',(r['collection'],r['id'],'Uncategorized'))
                else:
                    self._insert(r['id'],r,r['builtin'])
                    if r['id'] in activity:
                        a=activity[r['id']]; self.db.execute('INSERT OR REPLACE INTO activity(id,favorite,copied) VALUES(?,?,?)',(r['id'],a['favorite'],a['copied']))
        self.undo_record=None
    def backup(self,path):
        path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(path) as target:self.db.backup(target)
        return path
    def _insert(self,ident,e,builtin=0):
        self.db.execute('INSERT INTO commands VALUES(?,?,?,?,?,?,?,?)',(ident,*(e[k] for k in FIELDS),builtin))
    def save(self,entry,ident=None):
        e=normalize(entry)
        with self.db:
            e['collection']=self._collection(e['collection'])
            if ident:
                cur=self.db.execute('UPDATE commands SET collection=?, "group"=?, name=?, command=?, description=?, tags=? WHERE id=?',(*(e[k] for k in FIELDS),ident))
                if not cur.rowcount: raise ValueError('Command not found.')
            else:
                ident='user:'+uuid.uuid4().hex; self._insert(ident,e)
        return ident
    def delete(self,ident):
        rows=[r for r in self.commands() if r['id']==ident]; activity=self.activity()
        if not rows:raise ValueError('Command not found.')
        with self.db:
            self.db.execute('DELETE FROM commands WHERE id=?',(ident,)); self.db.execute('DELETE FROM activity WHERE id=?',(ident,))
        self.undo_record=('command',None,rows,{ident:activity[ident]} if ident in activity else {},False)
    def commands(self): return [dict(r) for r in self.db.execute('SELECT * FROM commands ORDER BY rowid')]
    def activity(self): return {r['id']:dict(r) for r in self.db.execute('SELECT * FROM activity')}
    def favorite(self,ident,value):
        with self.db: self.db.execute('INSERT INTO activity(id,favorite) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET favorite=excluded.favorite',(ident,int(value)))
    def copied(self,ident):
        with self.db: self.db.execute('INSERT INTO activity(id,copied) VALUES(?,?) ON CONFLICT(id) DO UPDATE SET copied=excluded.copied',(ident,time.time()))
    def setting(self,key,default=''):
        row=self.db.execute('SELECT value FROM settings WHERE key=?',(key,)).fetchone(); return row[0] if row else default
    def set_setting(self,key,value):
        with self.db: self.db.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(key,value))
    def export(self,path,collection=None):
        if collection is not None:self.info(collection)
        rows=[r for r in self.commands() if collection is None or r['collection']==collection]
        ids={r['id'] for r in rows}
        data={'format':'devref-library','version':1,'collections':[collection] if collection else [r['name'] for r in self.collection_info()+self.collection_info(True)],'commands':rows,'activity':[a for a in self.activity().values() if collection is None or a['id'] in ids]}
        Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def import_file(self,path):
        p=Path(path)
        if p.stat().st_size>20*1024*1024: raise ValueError('Import exceeds 20 MB.')
        data=json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(data,dict) or data.get('format')!='devref-library' or data.get('version')!=1: raise ValueError('Unsupported devref JSON format.')
        rows=data.get('commands',[]); cols=data.get('collections',[])
        if not isinstance(rows,list) or not isinstance(cols,list): raise ValueError('Invalid library.')
        existing={(r['collection'].casefold(),r['command'],r['name']):r['id'] for r in self.commands()}
        added=skipped=0; mapping={}
        with self.db:
            for c in cols:
                if not isinstance(c,str): raise ValueError('Invalid collection.')
                self._collection(c)
            for raw in rows:
                e=normalize(raw); e['collection']=self._collection(e['collection']); old=raw.get('id'); key=(e['collection'].casefold(),e['command'],e['name'])
                if key in existing: ident=existing[key]; skipped+=1
                else:
                    ident='user:'+uuid.uuid4().hex; self._insert(ident,e); existing[key]=ident; added+=1
                if isinstance(old,str): mapping[old]=ident
            for a in data.get('activity',[]):
                if not isinstance(a,dict): continue
                old=a.get('id'); ident=mapping.get(old) if isinstance(old,str) else None
                if not ident and isinstance(old,str) and old.startswith('kde:'): ident=old
                if ident and a.get('favorite')==1:
                    self.db.execute('INSERT INTO activity(id,favorite) VALUES(?,1) ON CONFLICT(id) DO UPDATE SET favorite=1',(ident,))
        return added,skipped
