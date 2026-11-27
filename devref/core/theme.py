# background, surface, raised, border, foreground, muted, green, blue, orange, purple, cyan, yellow
THEMES={
 'Devref Classic':('#141619','#191B1F','#25292E','#2C3036','#E3E5E8','#90959F','#A8C5A0','#89A9C9','#D0AA8F','#B9AEC8','#9ABCB9','#C9BE97'),
 'Catppuccin Mocha':('#1e1e2e','#181825','#313244','#45475a','#cdd6f4','#a6adc8','#a6e3a1','#89b4fa','#fab387','#cba6f7','#89dceb','#f9e2af'),
 'Tokyo Night':('#1a1b26','#16161e','#292e42','#414868','#c0caf5','#a9b1d6','#9ece6a','#7aa2f7','#ff9e64','#bb9af7','#7dcfff','#e0af68'),
 'Gruvbox Dark':('#282828','#1d2021','#3c3836','#504945','#ebdbb2','#bdae93','#b8bb26','#83a598','#fe8019','#d3869b','#8ec07c','#fabd2f'),
 'Nord':('#2e3440','#292e39','#3b4252','#4c566a','#eceff4','#d8dee9','#a3be8c','#81a1c1','#d08770','#b48ead','#88c0d0','#ebcb8b'),
 'Dracula':('#282a36','#21222c','#44475a','#565970','#f8f8f2','#bfc4dc','#50fa7b','#8be9fd','#ffb86c','#bd93f9','#8be9fd','#f1fa8c'),
 'One Dark':('#282c34','#21252b','#353b45','#4b5263','#abb2bf','#a1a9b7','#98c379','#61afef','#d19a66','#c678dd','#56b6c2','#e5c07b'),
}
def palette(name):
    p=dict(zip(('bg','surface','raised','border','fg','muted','green','blue','orange','purple','cyan','yellow'),THEMES.get(name,THEMES['Devref Classic'])))
    p['code']='#BDCBB9' if name=='Devref Classic' or name not in THEMES else p['green']
    # Darken the darker base surface consistently for all seven themes.
    base=min((p['bg'],p['surface']),key=lambda c:sum(int(c[i:i+2],16) for i in (1,3,5)))
    p['codeblock']='#'+''.join(f'{round(int(base[i:i+2],16)*.84):02x}' for i in (1,3,5))
    return p
def stylesheet(p):
    s='''
    QWidget {background:$bg;color:$fg;} QLabel {background:transparent;}
    QFrame#top {background:$surface;border-bottom:1px solid $border;}
    QFrame#footer {background:$surface;border-top:1px solid $border;}
    QFrame#rail {background:$surface;border-right:1px solid $border;}
    QFrame#detail {background:$bg;border-top:1px solid $border;}
    QLabel#brand {font-size:18px;font-weight:600;color:$fg;}
    QLabel#sectionTitle {font-size:13px;font-weight:600;}
    QPlainTextEdit#codePreview {background:$codeblock;color:$code;border:1px solid $border;border-radius:5px;padding:6px 9px;selection-background-color:$raised;}
    QLabel#codeSample {background:$surface;color:$code;border:1px solid $border;border-radius:4px;padding:10px;}
    QLabel#keycap {background:$surface;border:1px solid $border;border-radius:4px;padding:4px;}
    QWidget#workspace {background:transparent;}
    QPushButton#iconButton {background:transparent;padding:5px;border:1px solid transparent;min-width:16px;}
    QPushButton#railAction {background:transparent;text-align:left;border:1px solid transparent;padding:5px 8px;}
    QPushButton#railAction:hover,QPushButton#railAction:focus {background:$raised;}
    QPushButton#iconButton:hover,QPushButton#iconButton:focus {background:$raised;border:1px solid $border;}
    QPushButton#secondary {background:transparent;padding:6px;border:1px solid $border;}
    QPushButton#secondary:hover {background:$raised;}
    QListWidget#sidebarNav {background:transparent;border:0;}
    QListWidget#prefsNav::item {padding:8px 10px;border-radius:4px;}
    QScrollArea {border:0;}
    QCheckBox {spacing:7px;}
    QToolTip {background:$surface;color:$fg;border:1px solid $border;padding:5px;}
    QLabel#heading {font-size:24px;font-weight:600;}
    QLabel#muted {font-size:12px;color:$muted;}
    QLabel#eyebrow {font-size:11px;font-weight:600;color:$muted;}
    QLabel#feedback {color:$green;font-size:11px;}
    QListWidget {background:transparent;border:0;outline:0;}
    QListWidget::item {padding:8px 9px;margin:1px 0;border-radius:4px;}
    QListWidget::item:selected {background:$raised;color:$fg;border-left:2px solid $green;}
    QListWidget::item:hover:!selected {background:$surface;}
    QLineEdit,QPlainTextEdit,QComboBox {background:$surface;border:1px solid $border;border-radius:5px;padding:7px;selection-background-color:$raised;}
    QLineEdit:focus,QPlainTextEdit:focus,QComboBox:focus {border:1px solid $green;}
    QComboBox QAbstractItemView {background:$surface;color:$fg;selection-background-color:$raised;}
    QTreeWidget {background:$bg;border:0;outline:0;}
    QTreeWidget::item {padding:0 4px;border:0;}
    QTreeWidget::item:selected {background:$raised;color:$fg;}
    QTreeWidget::item:hover:!selected {background:$surface;}
    QHeaderView::section {background:$surface;color:$muted;border:0;border-bottom:1px solid $border;padding:7px;font-size:11px;}
    QPushButton {background:$raised;color:$fg;border:1px solid $border;border-radius:5px;padding:6px 10px;}
    QPushButton:hover {border-color:$green;} QPushButton:disabled {color:$muted;background:$surface;}
    QPushButton#scopeToggle {background:$surface;color:$muted;border:1px solid $border;border-radius:18px;padding:0 13px;font-weight:500;}
    QPushButton#scopeToggle:hover,QPushButton#scopeToggle:focus {border-color:$green;color:$fg;}
    QPushButton#scopeToggle:checked {background:$raised;color:$green;border:1px solid $green;font-weight:600;}
    QPushButton#scopeToggle:disabled {background:$surface;color:$muted;border:1px solid $border;}
    QPushButton#primary {background:$green;color:$bg;font-weight:600;border:1px solid $green;}
    QPushButton#primary:disabled {background:$surface;color:$muted;border:1px solid $border;}
    QMenu {background:$surface;border:1px solid $border;padding:5px;}
    QMenu::item {padding:8px 22px;border-radius:4px;} QMenu::item:selected {background:$raised;color:$green;}
    QTabWidget::pane {border:1px solid $border;border-radius:6px;} QTabBar::tab {background:$surface;padding:9px 12px;border-bottom:2px solid $surface;} QTabBar::tab:selected {color:$green;border-bottom:2px solid $green;}
    QPushButton:focus {border-color:$green;}
    QScrollBar:vertical {background:transparent;width:5px;} QScrollBar::handle:vertical {background:$border;border-radius:2px;min-height:24px;}
    QScrollBar::add-page,QScrollBar::sub-page {background:transparent;}
    QScrollBar::add-line,QScrollBar::sub-line {height:0;width:0;}
    '''
    for k in sorted(p,key=len,reverse=True): s=s.replace('$'+k,p[k])
    return s
