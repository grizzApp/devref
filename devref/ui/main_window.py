import hashlib
import re
import sqlite3
import difflib
from datetime import datetime
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QSize, QRect
from PyQt6.QtGui import QColor,QFont,QFontDatabase,QKeySequence,QShortcut,QPalette,QFontMetrics,QPainter,QTextOption,QIcon
from PyQt6.QtWidgets import (QApplication,QDialog,QWidget,QFrame,QLabel,QPushButton,QLineEdit,QPlainTextEdit,QComboBox,QVBoxLayout,QHBoxLayout,QBoxLayout,QFormLayout,QListWidget,QListWidgetItem,QTreeWidget,QTreeWidgetItem,QHeaderView,QAbstractItemView,QDialogButtonBox,QMessageBox,QInputDialog,QFileDialog,QScrollArea,QCheckBox,QMenu,QColorDialog,QTabWidget,QSizePolicy,QStyledItemDelegate,QStyle,QStackedWidget,QToolButton,QStyleOptionViewItem)
from ..core.database import Library,DATA,FIELDS
from ..core.theme import THEMES,palette,stylesheet
from ..services.kde_shortcuts import read_shortcuts
from .icons import icon,NAV_ICONS,PATHS

ROLE=Qt.ItemDataRole.UserRole
LIBRARY=['All commands','Favorites','Recently copied','My commands','Keybindings','Archived collections']
COLORS={'Git':'orange','Flutter':'blue','Go':'cyan','Linux':'green','Firebase / ADB':'yellow','Web / API':'cyan','SQL':'purple','Keybindings':'purple'}

def mono(size=10):
    font=QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    for family in ('JetBrains Mono','JetBrains Mono NL','Fira Code','DejaVu Sans Mono'):
        if family in QFontDatabase.families():font.setFamily(family);break
    font.setPointSize(size); return font

def label(text='',name=''):
    w=QLabel(text); w.setTextFormat(Qt.TextFormat.PlainText); w.setObjectName(name); return w

def button(text,fn,name=''):
    w=QPushButton(text); w.setObjectName(name); w.setAutoDefault(False); w.clicked.connect(fn); return w

NAV_META=Qt.ItemDataRole.UserRole+1

class SidebarDelegate(QStyledItemDelegate):
    def __init__(self,window):
        super().__init__(window.nav); self.window=window
    def sizeHint(self,option,index):
        data=index.data(NAV_META) or {}
        return QSize(56 if self.window.collapsed else 202, max(25,QFontMetrics(option.font).height()+8) if data.get('header') else max(30,QFontMetrics(option.font).height()+10))
    def paint(self,painter,option,index):
        w=self.window; p=w.p; d=index.data(NAV_META) or {}; r=option.rect
        painter.save(); painter.setRenderHint(QPainter.RenderHint.Antialiasing); painter.setClipRect(r)
        align=Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignLeft
        if d.get('header'):
            painter.setPen(QColor(p['muted'])); f=QFont(option.font); f.setPointSize(8); f.setWeight(QFont.Weight.Medium); painter.setFont(f)
            painter.drawText(r.adjusted(10,4,-6,0),align,d['header']); painter.restore(); return
        selected=bool(option.state & QStyle.StateFlag.State_Selected); hover=bool(option.state & QStyle.StateFlag.State_MouseOver)
        if selected or hover:
            painter.setPen(Qt.PenStyle.NoPen); painter.setBrush(QColor(p['raised'])); painter.drawRoundedRect(r.adjusted(1,1,-1,-1),4,4)
        if selected:
            painter.setBrush(QColor(p['green'])); painter.drawRoundedRect(QRect(r.x()+1,r.y()+5,2,r.height()-10),1,1)
        name=index.data(ROLE) or ''; collection=d.get('collection',False)
        # Expanded collections are deliberately text-only. Custom styles survive in the compact rail.
        if w.collapsed or not collection:
            x=r.x()+((r.width()-16)//2 if w.collapsed else 10); ir=QRect(x,r.y()+(r.height()-16)//2,16,16)
            color=(d.get('color') or p['muted']) if w.collapsed and collection else (p['fg'] if selected else p['muted'])
            ic=icon(d.get('icon','folder') if w.collapsed else NAV_ICONS.get(name,'folder'),color)
            if (w.collapsed and d.get('symbol')) or ic.isNull():
                painter.setPen(QColor(color)); painter.setFont(option.font); painter.drawText(ir,Qt.AlignmentFlag.AlignCenter,d.get('symbol') or name[:1])
            else:ic.paint(painter,ir)
        if not w.collapsed:
            f=QFont(option.font); f.setWeight(QFont.Weight.Medium if selected else QFont.Weight.Normal); painter.setFont(f); painter.setPen(QColor(p['fg']))
            count=str(d['count']) if 'count' in d and w.show_counts else ''
            cf=QFont(option.font); cf.setPointSize(8); fm=QFontMetrics(f); cm=QFontMetrics(cf)
            right=10+(cm.horizontalAdvance(count)+10 if count else 0); tr=r.adjusted(11 if collection else 34,0,-right,0)
            painter.drawText(tr,align,fm.elidedText(name,Qt.TextElideMode.ElideRight,max(0,tr.width())))
            if count:
                painter.setFont(cf); painter.setPen(QColor(p['muted'])); painter.drawText(r.adjusted(0,0,-10,0),Qt.AlignmentFlag.AlignVCenter|Qt.AlignmentFlag.AlignRight,count)
        painter.restore()

class ReferenceDelegate(QStyledItemDelegate):
    """Flat two-column rows; stack text on narrow windows or large command fonts."""
    def __init__(self,window):
        super().__init__(window.tree); self.window=window
    def stacked(self):
        return self.window.tree.columnWidth(0)<480 or self.window.command_size()>13
    def sizeHint(self,option,index):
        w=self.window; fm=QFontMetrics(option.font); cm=QFontMetrics(mono(w.command_size()))
        if not index.data(ROLE):return QSize(100,max(27,fm.height()+9))
        extra={'Compact':6,'Comfortable':12,'Spacious':22}.get(w.lib.setting('density','Comfortable'),12)
        height=fm.height()+cm.height()+3 if self.stacked() else max(fm.height(),cm.height())
        return QSize(100,max(28,height+extra))
    def paint(self,painter,option,index):
        w=self.window; p=w.p; ident=index.data(ROLE); r=option.rect
        painter.save(); painter.setClipRect(r)
        align=Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter
        if not ident:
            painter.fillRect(r,QColor(p['bg'])); painter.setPen(QColor(p['muted'])); f=QFont(option.font); f.setWeight(QFont.Weight.Medium); painter.setFont(f)
            name=str(index.data() or ''); fm=QFontMetrics(f); tr=r.adjusted(10,0,-10,0); name=fm.elidedText(name,Qt.TextElideMode.ElideRight,max(0,tr.width()))
            painter.drawText(tr,align,name); start=tr.x()+fm.horizontalAdvance(name)+12
            if start<tr.right():
                painter.setPen(QColor(p['border'])); painter.drawLine(start,r.center().y(),tr.right(),r.center().y())
            painter.restore(); return
        selected=bool(option.state & QStyle.StateFlag.State_Selected); hovered=bool(option.state & QStyle.StateFlag.State_MouseOver)
        painter.fillRect(r,QColor(p['raised'] if selected else p['surface'] if hovered else p['bg']))
        if selected and bool(option.state & QStyle.StateFlag.State_HasFocus):
            painter.setPen(QColor(p['green'])); painter.drawLine(r.x(),r.y()+4,r.x(),r.bottom()-4)
        row=w.entries.get(ident,{}); f=QFont(option.font); f.setWeight(QFont.Weight.Medium); cf=mono(w.command_size()); fm=QFontMetrics(f); cm=QFontMetrics(cf)
        if self.stacked():
            y=r.y()+max(1,(r.height()-fm.height()-cm.height()-3)//2); width=max(0,r.width()-20)
            nr=QRect(r.x()+10,y,width,fm.height()); cr=QRect(r.x()+10,y+fm.height()+3,width,cm.height())
        else:
            split=int(r.width()*.28); nr=r.adjusted(10,0,-(r.width()-split+12),0); cr=r.adjusted(split,0,-10,0)
        painter.setFont(f); painter.setPen(QColor(p['fg'])); painter.drawText(nr,align,fm.elidedText(str(row.get('name','')),Qt.TextElideMode.ElideRight,max(0,nr.width())))
        painter.setFont(cf); painter.setPen(QColor(p['code'])); text=str(row.get('command','')).replace('\n','  ↵  ')
        painter.drawText(cr,align,cm.elidedText(text,Qt.TextElideMode.ElideRight,max(0,cr.width()))); painter.restore()

class Editor(QDialog):
    def __init__(self,parent,collections,entry=None,default=''):
        super().__init__(parent); self.setWindowTitle('Edit command' if entry else 'New command'); self.resize(630,490); self.setMinimumWidth(520)
        self.entry=entry or {}; self.widgets={}; layout=QVBoxLayout(self); layout.setSpacing(12)
        layout.addWidget(label('Edit command' if entry else 'New command','heading')); layout.addWidget(label('Store a reusable command or workflow in your local library.','muted'))
        form=QFormLayout(); form.setHorizontalSpacing(16); form.setVerticalSpacing(12); form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow); layout.addLayout(form)
        for key,title in [('name','Name'),('collection','Collection'),('group','Section'),('command','Command / workflow'),('description','Description'),('tags','Tags (comma separated)')]:
            value=self.entry.get(key,'')
            if key=='collection':
                w=QComboBox(); w.setEditable(True); w.addItems(collections); w.setCurrentText(value or default or 'Personal')
            elif key in ('command','description'):
                w=QPlainTextEdit(value); w.setTabChangesFocus(True); w.setObjectName('commandInput' if key=='command' else 'descriptionInput')
            else: w=QLineEdit(value)
            if key=='command':
                w.setFont(mono(parent.command_size())); w.setPlaceholderText('e.g. git status -sb')
            if key in ('command','description'):
                # A predictable line-based height prevents adjacent fields from crowding.
                w.setFixedHeight(QFontMetrics(w.font()).lineSpacing()*(4 if key=='command' else 2)+22)
                if key=='description':w.setPlaceholderText('What does this command do?')
            form.addRow(title,w); self.widgets[key]=w
            if key in ('command','description'):
                form.labelForField(w).setAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        tip=label('Use <variable> placeholders if needed. Multiline workflows are supported. Commands are copied only.','muted'); tip.setWordWrap(True); layout.addWidget(tip)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName('primary')
        for b in buttons.buttons():b.setIcon(QIcon())
        buttons.accepted.connect(self.validate); buttons.rejected.connect(self.reject); layout.addStretch(); layout.addWidget(buttons)
    def result_data(self):
        return {k:(w.currentText() if isinstance(w,QComboBox) else w.toPlainText() if isinstance(w,QPlainTextEdit) else w.text()) for k,w in self.widgets.items()}
    def validate(self):
        from ..core.database import normalize
        try: normalize(self.result_data())
        except ValueError as exc: QMessageBox.warning(self,'Invalid command',str(exc)); return
        self.accept()

class MainWindow(QDialog):
    def __init__(self,app,library):
        super().__init__(); self.app=app; self.lib=library; self.keys=[]; self.key_error=''; self.active=library.setting('active','All commands'); self.entries={}; self.shortcuts=[]; self.selected=None
        self.theme_name=library.setting('theme','Devref Classic'); self.p=palette(self.theme_name)
        self.collapsed=library.setting('sidebar_collapsed','0')=='1'; self.show_counts=library.setting('sidebar_counts','1')=='1'; self.setWindowTitle('devref — Developer Reference'); self.setWindowFlags(self.windowFlags()|Qt.WindowType.WindowStaysOnTopHint); self.setMinimumSize(680,450)
        root=QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.setSpacing(0)
        top=QFrame(); top.setObjectName('top'); tl=QHBoxLayout(top); tl.setContentsMargins(16,9,14,9); tl.setSpacing(10)
        tl.addWidget(label('devref','brand')); tl.addStretch(); root.addWidget(top)
        body=QHBoxLayout(); body.setSpacing(0); root.addLayout(body,1)
        rail=QFrame(); rail.setObjectName('rail'); self.rail=rail; rl=QVBoxLayout(rail); rl.setContentsMargins(10,12,10,10); rl.setSpacing(6)
        self.workspace=QWidget(); self.workspace.setObjectName('workspace'); wl=QVBoxLayout(self.workspace); wl.setContentsMargins(10,3,8,5); wl.setSpacing(7)
        wl.addWidget(label('WORKSPACE','eyebrow')); wt=QHBoxLayout(); wt.setSpacing(8); self.workspace_icon=label(); self.workspace_icon.setFixedSize(16,16); wt.addWidget(self.workspace_icon); wt.addWidget(label('Personal library'),1); wl.addLayout(wt); rl.addWidget(self.workspace)
        self.nav=QListWidget(); self.nav.setObjectName('sidebarNav'); self.nav.setMouseTracking(True); self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.nav.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel); self.nav.setItemDelegate(SidebarDelegate(self)); rl.addWidget(self.nav,1)
        self.new_collection_btn=button('New collection',self.new_collection,'railAction'); self.new_collection_btn.setToolTip('Create a new collection'); rl.addWidget(self.new_collection_btn)
        railtools=QHBoxLayout(); self.railtools=railtools; railtools.setSpacing(4); self.sidebar_btn=button('',self.toggle_sidebar,'iconButton'); self.sidebar_btn.setToolTip('Toggle sidebar (Ctrl+B)'); railtools.addWidget(self.sidebar_btn); railtools.addStretch(); self.settings_btn=button('',self.settings,'iconButton'); self.settings_btn.setToolTip('Preferences'); railtools.addWidget(self.settings_btn); rl.addLayout(railtools)
        self.nav.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.nav.customContextMenuRequested.connect(self.nav_menu); body.addWidget(rail)
        work=QVBoxLayout(); work.setContentsMargins(19,14,19,12); work.setSpacing(10); body.addLayout(work,1)
        header=QHBoxLayout(); header.setSpacing(12); self.heading=label('Git','heading'); header.addWidget(self.heading); self.results=label('','muted'); header.addWidget(self.results); header.addStretch(); self.manage_btn=button('',self.manage_current,'iconButton'); self.manage_btn.setToolTip('Manage collection'); header.addWidget(self.manage_btn); self.add_btn=button('New command',self.add,'primary'); header.addWidget(self.add_btn); work.addLayout(header)
        searchrow=QHBoxLayout(); searchrow.setSpacing(8); self.search=QLineEdit(); self.search.setClearButtonEnabled(True); self.search.setToolTip('Ctrl+K — global search'); self.search.setFixedHeight(36); searchrow.addWidget(self.search,1)
        self.global_search=QPushButton('Global'); self.global_search.setObjectName('scopeToggle'); self.global_search.setCheckable(True); self.global_search.setAutoDefault(False); self.global_search.setFixedHeight(36); self.global_search.setMinimumWidth(82); self.global_search.setToolTip('Search all active collections instead of the current view (Ctrl+K)'); self.global_search.setAccessibleName('Global search'); self.global_search.setChecked(False); searchrow.addWidget(self.global_search)
        self.sort=QComboBox(); self.sort.addItems(['Default order','Name A–Z','Command A–Z','Favorites first']); self.sort.setFixedHeight(36); self.sort.setToolTip('Sort references'); searchrow.addWidget(self.sort); work.addLayout(searchrow)
        contextrow=QHBoxLayout(); self.sub=label('','muted'); self.sub.setWordWrap(True); contextrow.addWidget(self.sub,1); self.reload_btn=button('Reload KDE',self.reload,'railAction'); self.reload_btn.hide(); contextrow.addWidget(self.reload_btn); work.addLayout(contextrow)
        self.tree=QTreeWidget(); self.tree.setColumnCount(3); self.tree.setHeaderLabels(['Reference','Command','Favorite']); self.tree.setHeaderHidden(True); self.tree.setMouseTracking(True); self.tree.setItemDelegateForColumn(0,ReferenceDelegate(self)); self.tree.setRootIsDecorated(False); self.tree.setIndentation(0); self.tree.setUniformRowHeights(False); self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection); self.tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows); self.tree.setExpandsOnDoubleClick(False)
        h=self.tree.header(); h.setStretchLastSection(False); h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch); h.setSectionResizeMode(1,QHeaderView.ResizeMode.Fixed); self.tree.setColumnHidden(1,True); h.setSectionResizeMode(2,QHeaderView.ResizeMode.Fixed); self.tree.setColumnWidth(2,28); h.sectionResized.connect(lambda *_: QTimer.singleShot(0,self.tree.doItemsLayout)); work.addWidget(self.tree,1); self.empty=label('','muted'); self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter); self.empty.setWordWrap(True); work.addWidget(self.empty,1); self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu); self.tree.customContextMenuRequested.connect(self.command_menu)
        detail=QFrame(); detail.setObjectName('detail'); dl=QVBoxLayout(detail); dl.setContentsMargins(0,12,0,0); dl.setSpacing(12)
        dh=QHBoxLayout(); dh.addWidget(label('Command details','sectionTitle')); dh.addStretch(); self.star=button('☆',self.toggle_fav,'iconButton'); self.star.setToolTip('Toggle favorite (Ctrl+D)'); self.edit_btn=button('Edit',self.edit); self.edit_btn.setParent(self); self.delete_btn=button('Delete',self.delete); self.delete_btn.setParent(self); self.vars_btn=button('Fill variables',self.variables); self.detail_more=button('',self.detail_menu,'iconButton'); self.detail_more.setToolTip('Command actions'); self.copy_btn=button('Copy',self.copy,'primary'); self.copy_btn.setToolTip('Copy selected command (Enter)')
        for b in (self.vars_btn,self.copy_btn,self.star,self.detail_more): dh.addWidget(b)
        self.edit_btn.hide(); self.delete_btn.hide()
        dl.addLayout(dh)
        self.preview=QPlainTextEdit(); self.preview.setObjectName('codePreview'); self.preview.setReadOnly(True); self.preview.setTabChangesFocus(True); self.preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth); self.preview.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere); self.preview.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.preview.setMinimumWidth(0); self.preview.setFont(mono()); self.preview.setAccessibleName('Command preview'); self.preview.document().setDocumentMargin(3)
        self.note=label(); self.note.setWordWrap(True); self.note.setMinimumWidth(0); self.tags=label('','muted'); self.tags.setWordWrap(True)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setFrameShape(QFrame.Shape.NoFrame); inner=QWidget(); il=QVBoxLayout(inner); il.setContentsMargins(0,0,0,0); il.setSpacing(10); il.addWidget(self.preview); il.addWidget(self.note); il.addWidget(self.tags); il.addStretch(); scroll.setWidget(inner); scroll.setMinimumHeight(112); scroll.setMaximumHeight(192); dl.addWidget(scroll); work.addWidget(detail)
        foot=QFrame(); foot.setObjectName('footer'); fl=QHBoxLayout(foot); fl.setContentsMargins(15,6,15,6); self.count=label('','muted'); self.feedback=label('','feedback'); fl.addWidget(self.count); fl.addStretch(); fl.addWidget(self.feedback); self.undo_btn=button('Undo',self.undo,'railAction'); self.undo_btn.setEnabled(False); self.undo_btn.hide(); fl.addWidget(self.undo_btn); fl.addWidget(label('Ctrl+K search  ·  Esc close','muted')); root.addWidget(foot)
        self.timer=QTimer(self); self.timer.setSingleShot(True); self.timer.timeout.connect(self.feedback.clear)
        self.sort.currentIndexChanged.connect(lambda _:self.refresh()); self.nav.currentItemChanged.connect(self.navigate); self.search.textChanged.connect(lambda _:self.refresh()); self.global_search.toggled.connect(lambda _:self.refresh()); self.tree.currentItemChanged.connect(lambda *_:self.show_detail()); self.tree.itemDoubleClicked.connect(lambda *_:self.copy()); self.tree.itemClicked.connect(self.click_item)
        self.bind('Ctrl+Z',self.undo); self.bind('Ctrl+B',self.toggle_sidebar); self.bind('Ctrl+K',self.focus_search); self.bind('Ctrl+F',self.focus_search); self.bind('Ctrl+N',self.add); self.bind('Ctrl+E',self.edit); self.bind('Ctrl+D',self.toggle_fav); self.bind('Ctrl+R',self.reload); self.bind('Return',self.copy); self.bind('Enter',self.copy)
        for i,cat in enumerate(['All commands','Keybindings','Git','Flutter','Go','Linux','Firebase / ADB','Web / API','SQL'],1): self.bind(f'Ctrl+{i}',lambda cat=cat:self.select(cat))
        s=QShortcut(QKeySequence('Down'),self.search); s.setContext(Qt.ShortcutContext.WidgetShortcut); s.activated.connect(self.tree.setFocus); self.shortcuts.append(s)
        self.load_keys(); self.apply_theme(self.theme_name); self.update_nav(self.active); self.apply_preferences(); self.apply_sidebar(); self.search.setFocus()
    def bind(self,key,fn):
        s=QShortcut(QKeySequence(key),self); s.activated.connect(fn); self.shortcuts.append(s)
    def notify(self,text): self.feedback.setText(text); self.timer.start(4200)
    def load_keys(self):
        try:
            self.keys=[dict(id='kde:'+hashlib.sha256((g+'\0'+n+'\0'+k).encode()).hexdigest()[:32],collection='Keybindings',group=g,name=n,command=k,description='Active KDE global shortcut · '+g,tags='',builtin=1) for g,n,k in read_shortcuts()]; self.key_error=''
        except OSError as exc: self.keys=[]; self.key_error=str(exc)
    def reload(self): self.load_keys(); self.refresh(); self.notify('KDE config unavailable' if self.key_error else 'KDE shortcuts refreshed')
    def apply_sidebar(self):
        self.rail.setFixedWidth(58 if self.collapsed else 220); self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff if self.collapsed else Qt.ScrollBarPolicy.ScrollBarAsNeeded); self.workspace.setVisible(not self.collapsed); self.railtools.setDirection(QBoxLayout.Direction.TopToBottom if self.collapsed else QBoxLayout.Direction.LeftToRight); self.new_collection_btn.setText(('+' if self.new_collection_btn.icon().isNull() else '') if self.collapsed else 'New collection')
        for i in range(self.nav.count()):
            item=self.nav.item(i); meta=item.data(NAV_META) or {}; item.setHidden(self.collapsed and bool(meta.get('header')))
        self.nav.doItemsLayout(); self.nav.viewport().update(); QTimer.singleShot(0,self.resize_preview)
    def toggle_sidebar(self):
        self.collapsed=not self.collapsed; self.lib.set_setting('sidebar_collapsed','1' if self.collapsed else '0'); self.apply_sidebar()
    def update_nav(self,select=None):
        select=select or self.active; self.nav.blockSignals(True); self.nav.clear()
        metadata={r['name']:r for r in self.lib.collection_info()+self.lib.collection_info(True)}; counts={}
        for r in self.lib.commands():counts[r['collection']]=counts.get(r['collection'],0)+1
        def heading(text):
            item=QListWidgetItem(text); item.setData(NAV_META,{'header':text}); item.setFlags(Qt.ItemFlag.NoItemFlags); self.nav.addItem(item)
        def row(name):
            m=metadata.get(name); color=m['color'] or self.p[COLORS.get(name,'muted')] if m else self.p['muted']; custom=(m or {}).get('icon',''); data={'collection':bool(m),'color':color,'icon':custom if custom in PATHS else NAV_ICONS.get(name,'folder')}
            if custom and custom not in PATHS:data['symbol']=custom[:3]
            if m:data['count']=counts.get(name,0)
            item=QListWidgetItem(name); item.setData(ROLE,name); item.setData(NAV_META,data); item.setToolTip(name+(f" · {data['count']} references" if m else '')); self.nav.addItem(item)
            if name==select:self.nav.setCurrentItem(item)
        heading('LIBRARY')
        for name in LIBRARY[:-1]:row(name)
        heading('COLLECTIONS')
        for name in self.lib.collections():row(name)
        heading('MANAGE'); row('Archived collections')
        if select=='Archived collections' or (select in metadata and metadata[select]['archived']):
            for r in self.lib.collection_info(True):row(r['name'])
        if not self.nav.currentItem():self.nav.setCurrentRow(1)
        self.active=self.nav.currentItem().data(ROLE); self.nav.blockSignals(False); self.lib.set_setting('active',self.active); self.apply_sidebar(); self.refresh()
    def navigate(self,current,previous):
        if current is None or not current.data(ROLE):return
        self.active=current.data(ROLE); self.lib.set_setting('active',self.active);
        if self.active=='Archived collections':self.update_nav(self.active)
        self.search.blockSignals(True); self.search.clear(); self.search.blockSignals(False); self.global_search.blockSignals(True); self.global_search.setChecked(False); self.global_search.blockSignals(False); self.refresh(); self.search.setFocus()
    def select(self,name):
        for i in range(self.nav.count()):
            if self.nav.item(i).data(ROLE)==name:self.nav.setCurrentRow(i);break
    def focus_search(self):
        if not self.global_search.isEnabled():self.select('All commands')
        self.global_search.setChecked(True); self.search.setFocus(); self.search.selectAll()
    def apply_theme(self,name):
        self.theme_name=name; self.p=palette(name); self.setStyleSheet(stylesheet(self.p)); self.lib.set_setting('theme',name)
        self.workspace_icon.setPixmap(icon('folder',self.p['muted'],16).pixmap(16,16))
        for widget,name in [(self.sidebar_btn,'panel'),(self.settings_btn,'settings'),(self.new_collection_btn,'plus'),(self.manage_btn,'more'),(self.add_btn,'plus'),(self.detail_more,'more'),(self.copy_btn,'copy')]:
            widget.setIcon(icon(name,self.p['bg'] if widget in (self.add_btn,self.copy_btn) else self.p['muted'])); widget.setIconSize(QSize(17,17))
            if widget in (self.sidebar_btn,self.settings_btn,self.manage_btn,self.detail_more):widget.setText({'panel':'≡','settings':'⚙','more':'…'}[name] if widget.icon().isNull() else '')
        self.update_nav(); self.refresh()
    def refresh(self,preferred=None):
        if not hasattr(self,'tree'):return
        previous=preferred or (self.selected or {}).get('id'); archived={r['name'] for r in self.lib.collection_info(True)}; allrows=self.keys+self.lib.commands(); visible=[r for r in allrows if r['collection'] not in archived]; self.entries={r['id']:r for r in allrows}; act=self.lib.activity(); cat=self.active; query=self.search.text().casefold().split()
        if cat=='Archived collections': rows=[r for r in allrows if r['collection'] in archived]
        elif cat in archived: rows=[r for r in allrows if r['collection']==cat]
        elif self.global_search.isChecked() and query or cat=='All commands': rows=visible
        elif cat=='Favorites': rows=[r for r in visible if act.get(r['id'],{}).get('favorite')]
        elif cat=='Recently copied': rows=sorted((r for r in visible if act.get(r['id'],{}).get('copied')),key=lambda r:act[r['id']]['copied'],reverse=True)[:50]
        elif cat=='My commands': rows=[r for r in visible if not r['builtin']]
        else: rows=[r for r in allrows if r['collection']==cat]
        def match(r):
            hay=' '.join(str(r[k]) for k in FIELDS).casefold().replace('meta','meta super')
            return all(q in hay or (len(q)>=4 and any(difflib.SequenceMatcher(None,q,w).ratio()>=.78 for w in hay.split())) for q in query)
        matches=[r for r in rows if match(r)]
        order=self.sort.currentIndex()
        if order==1:matches.sort(key=lambda r:r['name'].casefold())
        elif order==2:matches.sort(key=lambda r:r['command'].casefold())
        elif order==3:matches.sort(key=lambda r:not act.get(r['id'],{}).get('favorite'))
        self.manage_btn.setEnabled(cat not in LIBRARY); self.results.setText(f'{len(matches)} references'); self.search.setPlaceholderText('Search all commands…' if (self.global_search.isChecked() or cat=='All commands') and cat not in archived and cat!='Archived collections' else 'Search in '+cat+'…'); self.global_search.setEnabled(cat not in archived and cat!='Archived collections')
        self.empty.setText('No matching references. Try a shorter search or another collection.' if query else 'Nothing here yet. Add a command or select another collection.'); self.empty.setVisible(not matches); self.tree.setVisible(bool(matches))
        self.heading.setText(cat); self.heading.setStyleSheet('color:'+self.p['fg']); self.sub.setText('KDE shortcuts unavailable: '+self.key_error if cat=='Keybindings' and self.key_error else ''); self.sub.setVisible(bool(self.sub.text())); self.reload_btn.setVisible(cat=='Keybindings')
        self.tree.blockSignals(True); self.tree.clear(); first=None; wanted=None; groups={}
        for r in matches:
            g='Recently copied' if cat=='Recently copied' and not (query and self.global_search.isChecked()) else r['collection']+' / '+r['group'] if cat in LIBRARY or self.global_search.isChecked() and query else r['group']; groups.setdefault(g,[]).append(r)
        for g,entries in groups.items():
            parent=QTreeWidgetItem([g,'','']); parent.setFlags(Qt.ItemFlag.ItemIsEnabled); self.tree.addTopLevelItem(parent)
            for c in range(3): parent.setBackground(c,QColor(self.p['bg'])); parent.setForeground(c,QColor(self.p['muted']))
            for r in entries:
                star='★' if act.get(r['id'],{}).get('favorite') else ''; cmd=r['command'].replace('\n',' ↵ '); item=QTreeWidgetItem([r['name'],cmd,star]); item.setData(0,ROLE,r['id']); item.setFont(1,mono(self.command_size())); item.setToolTip(1,r['command']); item.setToolTip(0,r['command']+'\n\n'+r['description']); item.setForeground(1,QColor(self.p['code'])); item.setForeground(2,QColor(self.p['muted'])); item.setTextAlignment(2,Qt.AlignmentFlag.AlignCenter); parent.addChild(item)
                if first is None:first=item
                if r['id']==previous:wanted=item
            parent.setExpanded(True)
        if wanted or first:self.tree.setCurrentItem(wanted or first)
        self.tree.blockSignals(False); self.count.setText(f'Local SQLite  ·  {len(matches)} / {len(rows)} references'); self.undo_btn.setVisible(bool(self.lib.undo_record)); self.undo_btn.setEnabled(bool(self.lib.undo_record)); self.show_detail()
    def show_detail(self):
        item=self.tree.currentItem(); self.selected=self.entries.get(item.data(0,ROLE)) if item else None; r=self.selected; editable=bool(r and not r['id'].startswith('kde:'))
        self.edit_btn.setEnabled(editable); self.delete_btn.setEnabled(editable); self.copy_btn.setEnabled(bool(r)); self.star.setEnabled(bool(r)); self.vars_btn.setEnabled(bool(editable and re.search(r'<[\w.-]+>',r['command']))); self.vars_btn.setVisible(self.vars_btn.isEnabled()); self.detail_more.setEnabled(bool(r))
        self.preview.setVisible(bool(r)); self.tags.setVisible(bool(r))
        if not r:self.preview.clear(); self.note.setText('No command selected.'); self.tags.clear(); self.star.setText('☆'); return
        if self.preview.toPlainText()!=r['command']:
            self.preview.setPlainText(r['command'])
        self.resize_preview()
        self.note.setText(r['description'] or r['name']); self.tags.setText((r['collection']+' / '+r['group'])+('  ·  '+r['tags'] if r['tags'] else '')); self.star.setText('★' if self.lib.activity().get(r['id'],{}).get('favorite') else '☆')
    def resize_preview(self):
        # Keep short commands compact and long workflows scrollable, preserving literal text.
        if not hasattr(self,'preview'):return
        fm=QFontMetrics(self.preview.font()); width=max(80,self.preview.width()-30)
        lines=sum(max(1,(fm.horizontalAdvance(line)+width-1)//width) for line in self.preview.toPlainText().split('\n'))
        height=fm.lineSpacing()*max(1,min(4,lines))+24
        if self.preview.height()!=height or self.preview.minimumHeight()!=height:self.preview.setFixedHeight(height)
    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'preview'):QTimer.singleShot(0,self.resize_preview)
    def click_item(self,item,column):
        if column==2 and item.data(0,ROLE): self.toggle_fav()
    def toggle_fav(self):
        if self.selected:
            ident=self.selected['id']; old=self.lib.activity().get(ident,{}).get('favorite'); self.lib.favorite(ident,not old); self.refresh(ident); self.notify('Removed from favorites' if old else 'Added to favorites')
    def copy(self,text=None):
        if not self.selected:return
        if not isinstance(text,str):text=self.selected['command']
        self.app.clipboard().setText(text); self.lib.copied(self.selected['id']); self.notify('Copied to clipboard')
        if self.active=='Recently copied': self.refresh(self.selected['id'])
    def add(self): self.open_editor(None)
    def edit(self):
        if self.selected and not self.selected['id'].startswith('kde:'):self.open_editor(self.selected)
    def open_editor(self,r):
        dialog=Editor(self,self.lib.collections(),r,self.active if self.active not in LIBRARY else '')
        if dialog.exec()==QDialog.DialogCode.Accepted:
            try:
                ident=self.lib.save(dialog.result_data(),r['id'] if r else None); target=next(x['collection'] for x in self.lib.commands() if x['id']==ident); self.search.clear(); self.global_search.setChecked(False); self.update_nav(target); self.refresh(ident); self.notify('Command saved')
            except (ValueError,OSError,sqlite3.Error) as exc: QMessageBox.warning(self,'Save failed',str(exc))
    def delete(self):
        r=self.selected
        if not r or r['id'].startswith('kde:'):return
        if QMessageBox.question(self,'Delete command',f'Delete {r["name"]}? This removes the reference only.',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:self.lib.delete(r['id']); self.undo_btn.setEnabled(True); self.update_nav(); self.notify('Command deleted · Ctrl+Z to undo')
    def new_collection(self):
        dialog=QDialog(self); dialog.setWindowTitle('New collection'); dialog.setMinimumWidth(360)
        layout=QVBoxLayout(dialog); layout.setContentsMargins(18,16,18,16); layout.setSpacing(12)
        layout.addWidget(label('Collection name','sectionTitle')); name_input=QLineEdit(); name_input.setPlaceholderText('e.g. Personal scripts'); layout.addWidget(name_input)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); save=buttons.button(QDialogButtonBox.StandardButton.Ok); save.setText('Create'); save.setObjectName('primary'); save.setDefault(True); save.setEnabled(False)
        for b in buttons.buttons():b.setIcon(QIcon())
        name_input.textChanged.connect(lambda text:save.setEnabled(bool(text.strip()))); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); layout.addWidget(buttons); name_input.setFocus()
        if dialog.exec()==QDialog.DialogCode.Accepted:
            name=name_input.text().strip()
            try:self.update_nav(self.lib.add_collection(name)); self.search.clear(); self.notify('Collection ready')
            except ValueError as exc: QMessageBox.warning(self,'Invalid collection',str(exc))
    def command_size(self):
        try:return max(8,min(18,int(self.lib.setting('command_size','10'))))
        except ValueError:return 10
    def apply_preferences(self):
        family=self.lib.setting('ui_font','Inter'); font=QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
        if family in QFontDatabase.families():font.setFamily(family)
        font.setPointSize(10); self.app.setFont(font); self.setFont(font)
        self.preview.setFont(mono(self.command_size())); self.nav.doItemsLayout(); self.nav.viewport().update(); density=self.lib.setting('density','Comfortable'); self.tree.doItemsLayout(); self.refresh()
    def detail_menu(self):
        if not self.selected:return
        m=QMenu(self); m.addAction('Copy command',self.copy); m.addAction('Toggle favorite',self.toggle_fav)
        if not self.selected['id'].startswith('kde:'):
            m.addAction('Edit command',self.edit); m.addAction('Delete command…',self.delete)
        m.exec(self.detail_more.mapToGlobal(self.detail_more.rect().bottomLeft()))
    def command_menu(self,pos):
        item=self.tree.itemAt(pos)
        if not item or not item.data(0,ROLE):return
        self.tree.setCurrentItem(item); m=QMenu(self); m.addAction('Copy',self.copy); m.addAction('Toggle favorite',self.toggle_fav)
        if self.selected and not self.selected['id'].startswith('kde:'):m.addAction('Edit',self.edit); m.addAction('Delete',self.delete)
        m.exec(self.tree.viewport().mapToGlobal(pos))
    def nav_menu(self,pos):
        item=self.nav.itemAt(pos)
        if item and item.data(ROLE):self.collection_menu(item.data(ROLE),self.nav.viewport().mapToGlobal(pos))
    def manage_current(self):self.collection_menu(self.active,self.manage_btn.mapToGlobal(self.manage_btn.rect().bottomLeft()))
    def collection_menu(self,name,pos):
        if not name or name in LIBRARY:return
        m=QMenu(self); info=self.lib.info(name)
        for text,action in [('Rename','rename'),('Change color / icon','style'),('Duplicate','duplicate'),('Export JSON','export')]:m.addAction(text,lambda checked=False,a=action:self.collection_action(name,a))
        if info['archived']:m.addAction('Restore from archive',lambda:self.collection_action(name,'restore'))
        else:
            m.addAction('Move up',lambda:self.collection_action(name,'up')); m.addAction('Move down',lambda:self.collection_action(name,'down')); m.addAction('Archive',lambda:self.collection_action(name,'archive'))
        m.addSeparator(); m.addAction('Delete collection…',lambda:self.collection_action(name,'delete')); m.exec(pos)
    def collection_action(self,name,action):
        try:
            target=name
            if action in ('rename','duplicate'):
                new,ok=QInputDialog.getText(self,action.title(),'Collection name:',text=name if action=='rename' else name+' copy')
                if not ok:return
                target=self.lib.rename_collection(name,new) if action=='rename' else self.lib.duplicate_collection(name,new)
            elif action=='style':
                info=self.lib.info(name); color=QColorDialog.getColor(QColor(info['color'] or self.p['green']),self,'Collection color')
                if not color.isValid():return
                icon,ok=QInputDialog.getText(self,'Collection icon','Compact sidebar icon (git, code, folder, terminal, phone, flame, database, globe) or custom symbol:',text=info['icon'])
                if not ok:return
                self.lib.set_collection_style(name,color.name(),icon)
            elif action=='export':
                path,_=QFileDialog.getSaveFileName(self,'Export collection',str(Path.home()/'devref-collection.json'),'JSON (*.json)')
                if path:self.lib.export(path,name); self.notify('Collection exported')
                return
            elif action in ('up','down'):self.lib.reorder(name,-1 if action=='up' else 1)
            elif action in ('archive','restore'):
                self.lib.archive_collection(name,action=='archive'); target='Archived collections' if action=='archive' else name
            elif action=='delete':
                count=sum(r['collection']==name for r in self.lib.commands()); d=QMessageBox(self); d.setWindowTitle('Delete collection'); d.setText(f'Delete “{name}” ({count} commands)?'); d.setInformativeText('Move references to Uncategorized or remove all references. Undo is available until the next deletion or app exit.')
                move=d.addButton('Move to Uncategorized',QMessageBox.ButtonRole.AcceptRole); move.setEnabled(name.casefold()!='uncategorized'); remove=d.addButton('Delete all references',QMessageBox.ButtonRole.DestructiveRole); cancel=d.addButton(QMessageBox.StandardButton.Cancel); d.setDefaultButton(cancel); d.exec()
                if d.clickedButton() not in (move,remove):return
                self.lib.delete_collection(name,d.clickedButton()==move); self.undo_btn.setEnabled(True); target='All commands'
            self.search.clear(); self.update_nav(target); self.notify('Collection updated')
        except (ValueError,OSError,sqlite3.Error) as exc:QMessageBox.warning(self,'Collection action failed',str(exc))
    def undo(self):
        if not self.lib.undo_record:return
        try:self.lib.undo(); self.undo_btn.setEnabled(False); self.update_nav(); self.notify('Deletion undone')
        except (ValueError,sqlite3.Error) as exc:QMessageBox.warning(self,'Undo failed',str(exc))
    def variables(self):
        r=self.selected
        if not r:return
        tokens=list(dict.fromkeys(re.findall(r'<([\w.-]+)>',r['command'])))
        if not tokens:return
        d=QDialog(self); d.setWindowTitle('Fill command variables'); d.resize(560,300); layout=QVBoxLayout(d); f=QFormLayout(); layout.addLayout(f); fields={}
        for t in tokens: fields[t]=QLineEdit(); f.addRow(t,fields[t])
        note=label('Literal substitution only. Review quoting and shell metacharacters before running manually.','muted'); note.setWordWrap(True); layout.addWidget(note)
        preview=QPlainTextEdit(); preview.setReadOnly(True); layout.addWidget(preview)
        def update():preview.setPlainText(re.sub(r'<([\w.-]+)>',lambda m:fields[m[1]].text() or m[0],r['command']))
        for w in fields.values():w.textChanged.connect(lambda _:update())
        update(); buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel); buttons.button(QDialogButtonBox.StandardButton.Ok).setText('Copy preview'); buttons.accepted.connect(d.accept); buttons.rejected.connect(d.reject); layout.addWidget(buttons)
        if d.exec()==QDialog.DialogCode.Accepted:self.copy(preview.toPlainText())
    def settings(self):
        d=QDialog(self); d.setWindowTitle('devref — Preferences'); d.resize(700,490); d.setMinimumSize(570,380)
        l=QVBoxLayout(d); l.setContentsMargins(0,0,0,0); l.setSpacing(0)
        body=QHBoxLayout(); body.setSpacing(0); l.addLayout(body,1)
        rail=QFrame(); rail.setObjectName('rail'); rail.setFixedWidth(170); rl=QVBoxLayout(rail); rl.setContentsMargins(8,12,8,8)
        nav=QListWidget(); nav.setObjectName('prefsNav'); nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); rl.addWidget(nav); body.addWidget(rail)
        stack=QStackedWidget(); body.addWidget(stack,1)
        def page(title,description=''):
            nav.addItem(QListWidgetItem(title)); area=QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.Shape.NoFrame); content=QWidget(); v=QVBoxLayout(content); v.setContentsMargins(22,20,22,20); v.setSpacing(13); v.addWidget(label(title,'heading'))
            if description:
                intro=label(description,'muted'); intro.setWordWrap(True); v.addWidget(intro)
            area.setWidget(content); stack.addWidget(area); return v
        general=page('General','Personal, offline command library.')
        general.addWidget(label('KDE global shortcuts','sectionTitle')); info=label('Refresh keybindings from the KDE configuration. Commands are copied, never executed.','muted'); info.setWordWrap(True); general.addWidget(info)
        reload_btn=button('Reload KDE shortcuts',self.reload,'secondary'); general.addWidget(reload_btn,0,Qt.AlignmentFlag.AlignLeft); general.addStretch()
        appearance=page('Appearance','Customize the look and typography of devref.')
        f=QFormLayout(); f.setSpacing(12); f.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow); appearance.addLayout(f)
        theme=QComboBox(); theme.addItems(list(THEMES)); theme.setCurrentText(self.theme_name); f.addRow('Theme',theme)
        font=QComboBox(); font.addItems(['Inter','System default','JetBrains Mono']); font.setCurrentText(self.lib.setting('ui_font','Inter')); f.addRow('Interface font',font)
        size=QComboBox(); size.setObjectName('commandFontSize'); size.addItems([str(n) for n in range(8,19)]); size.setCurrentText(str(self.command_size())); f.addRow('Command font (pt)',size)
        density=QComboBox(); density.addItems(['Compact','Comfortable','Spacious']); density.setCurrentText(self.lib.setting('density','Comfortable')); f.addRow('Row density',density)
        appearance.addSpacing(8); appearance.addWidget(label('Command font preview','muted')); sample=label('git status -sb','codeSample'); sample.setFont(mono(int(size.currentText()))); appearance.addWidget(sample); appearance.addStretch()
        theme.currentTextChanged.connect(self.apply_theme)
        def preferences(*_):
            for k,v in [('ui_font',font.currentText()),('command_size',str(int(size.currentText()))),('density',density.currentText())]:self.lib.set_setting(k,v)
            self.apply_preferences(); sample.setFont(mono(int(size.currentText())))
        font.currentTextChanged.connect(preferences); size.currentTextChanged.connect(preferences); density.currentTextChanged.connect(preferences)
        sidebar=page('Sidebar','Configure the navigation rail.')
        counter=QCheckBox('Show collection counters'); counter.setChecked(self.show_counts); sidebar.addWidget(counter)
        def toggle_counts(value):self.show_counts=value; self.lib.set_setting('sidebar_counts','1' if value else '0'); self.nav.viewport().update()
        counter.toggled.connect(toggle_counts)
        compact=QCheckBox('Use compact sidebar'); compact.setChecked(self.collapsed); sidebar.addWidget(compact)
        compact.toggled.connect(lambda v:self.toggle_sidebar() if v!=self.collapsed else None); note=label('Collection colors and icons appear only in the compact sidebar.','muted'); note.setWordWrap(True); sidebar.addWidget(note); sidebar.addStretch()
        shortcuts=page('Shortcuts'); k=QFormLayout(); k.setSpacing(9); shortcuts.addLayout(k)
        for key,action in [('Super+H','Open devref (KDE binding)'),('Ctrl+K','Global search'),('Ctrl+N','New command'),('Ctrl+E','Edit command'),('Ctrl+D','Toggle favorite'),('Ctrl+Z','Undo deletion'),('Ctrl+B','Collapse sidebar'),('Ctrl+R','Reload KDE'),('Ctrl+1–9','Switch collection'),('Enter','Copy command'),('Esc','Close window')]:
            keylabel=label(key,'keycap'); keylabel.setFont(mono(9)); k.addRow(keylabel,label(action))
        shortcuts.addStretch()
        storage=page('Storage & Backup','Your library is stored locally in SQLite.'); info=label(str(self.lib.path),'muted'); info.setWordWrap(True); storage.addWidget(info)
        for text,fn in [('Export JSON',self.export_json),('Import JSON (merge)',self.import_json),('Create SQLite backup',self.backup_dialog)]:storage.addWidget(button(text,lambda checked=False,fn=fn:fn(d),'secondary'),0,Qt.AlignmentFlag.AlignLeft)
        storage.addStretch()
        about=page('About','devref 7.1 · Quiet Terminal'); text=label('Personal developer reference for KDE Plasma. Local-first, offline, and copy-only.'); text.setWordWrap(True); about.addWidget(text); about.addStretch()
        nav.currentRowChanged.connect(stack.setCurrentIndex); nav.setCurrentRow(1)
        foot=QFrame(); foot.setObjectName('footer'); fl=QHBoxLayout(foot); fl.setContentsMargins(14,9,14,9); fl.addWidget(label('Changes save automatically','muted')); fl.addStretch(); fl.addWidget(button('Done',d.accept,'primary')); l.addWidget(foot); d.exec()
    def backup_dialog(self,parent):
        path,_=QFileDialog.getSaveFileName(parent,'SQLite backup',str(Path.home()/f'devref-{datetime.now():%Y%m%d-%H%M%S}.db'),'SQLite (*.db)')
        if not path:return
        try:
            if Path(path).resolve()==self.lib.path.resolve():raise ValueError('Choose a different file from the live database.')
            self.lib.backup(path); QMessageBox.information(parent,'Backup complete',path)
        except (ValueError,OSError,sqlite3.Error) as exc:QMessageBox.warning(parent,'Backup failed',str(exc))
    def export_json(self,parent):
        path,_=QFileDialog.getSaveFileName(parent,'Export library',str(Path.home()/'devref-library.json'),'JSON (*.json)')
        if path:
            try:self.lib.export(path); QMessageBox.information(parent,'Export complete','Library exported. Keep a copy of the SQLite file for an exact full backup.')
            except OSError as exc: QMessageBox.warning(parent,'Export failed',str(exc))
    def import_json(self,parent):
        path,_=QFileDialog.getOpenFileName(parent,'Merge library',str(Path.home()),'JSON (*.json)')
        if path:
            try:
                a,s=self.lib.import_file(path); self.update_nav(); QMessageBox.information(parent,'Import complete',f'Added {a}; skipped {s} matching entries. Existing commands were not overwritten.')
            except Exception as exc: QMessageBox.warning(parent,'Import failed',str(exc))


def run():
    import sys
    app=QApplication(sys.argv); app.setApplicationName('devref'); app.setStyle('Fusion'); app.setWindowIcon(icon('terminal','#A8C5A0',32))
    try: lib=Library(); window=MainWindow(app,lib)
    except Exception as exc: QMessageBox.critical(None,'devref startup failed',str(exc)); return 1
    screen=app.primaryScreen().availableGeometry()
    try:w,h=map(int,lib.setting('window_size','1120,790').split(','))
    except ValueError:w,h=1120,790
    window.resize(min(max(w,680),int(screen.width()*.94)),min(max(h,450),int(screen.height()*.9)))
    window.exec(); lib.set_setting('window_size',f'{window.width()},{window.height()}'); lib.db.close(); return 0
