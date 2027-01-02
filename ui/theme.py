# The look of the window: colours and the Qt style sheet.
# Soft violet background, a violet accent, a lime "can be freed" callout.
# The layout follows the style of LionOrganizer, the reference project. The colours are our own.


class Colors:
    def __init__(self, isDark):
        self.isDark = isDark
        if isDark:
            self.page = "#14111f"
            self.side = "#100d19"
            self.card = "#201b30"
            self.subtle = "#2a2440"
            self.line = "#2d2742"
            self.lineStrong = "#40385c"
            self.text = "#f0edfb"
            self.textSoft = "#c3bcd8"
            self.textMuted = "#958dae"
            self.accent = "#a08bff"
            self.accentSoft = "#33285c"
            self.accentText = "#161214"              # on the accent colour
            self.track = "#332c4b"
            self.danger = "#e66767"
            self.dangerSoft = "#3b2233"
            self.dangerText = "#161214"              # on the red button. White is hard to read here
            self.button = "#f0edfb"
            self.buttonText = "#161224"
        else:
            self.page = "#faf9ff"
            self.side = "#f0edfb"
            self.card = "#ffffff"
            self.subtle = "#f1eefb"
            self.line = "#e0daf3"
            self.lineStrong = "#cbc2e8"
            self.text = "#1b1630"
            self.textSoft = "#524a6b"
            self.textMuted = "#6d6685"
            self.accent = "#5b3fd6"
            self.accentSoft = "#e8e2fc"
            self.accentText = "#ffffff"              # on the accent colour
            self.track = "#e6e1f4"
            self.danger = "#c8302a"
            self.dangerSoft = "#fbe5e6"
            self.dangerText = "#ffffff"
            self.button = "#1b1630"
            self.buttonText = "#ffffff"
        self.callout = "#c3e65a"                     # lime, the same in both themes
        self.calloutText = "#1b1630"
        self.calloutSoft = "#47541b"                 # the softer part of the big number on it


def styleSheet(c):
    return """
QMainWindow, QDialog { background: %(page)s; }
QWidget { color: %(text)s; font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif; font-size: 13px; }
QToolTip { background: %(card)s; color: %(text)s; border: 1px solid %(lineStrong)s; padding: 4px; }

QToolBar { background: %(side)s; border: none; border-bottom: 1px solid %(line)s; padding: 4px 10px; spacing: 6px; }
QToolButton { background: %(card)s; border: 1px solid %(lineStrong)s; border-radius: 8px; padding: 4px 12px; font-weight: 600; }
QToolButton:hover { background: %(subtle)s; }
QToolButton:disabled { color: %(textMuted)s; background: %(page)s; border-color: %(line)s; }

QWidget#sidebar { background: %(side)s; border-right: 1px solid %(line)s; }
QLabel#brand { font-size: 14px; font-weight: 800; padding: 0 16px 0 4px; }
QLabel#sideTitle { font-size: 11px; font-weight: 700; color: %(textSoft)s; letter-spacing: 1px; padding: 8px 12px; border-top: 1px solid %(line)s; border-bottom: 1px solid %(line)s; }
QFrame#folderCard { background: %(card)s; border: 1px solid %(line)s; border-radius: 10px; }
QLabel#smallMuted { color: %(textMuted)s; font-size: 11px; }
QWidget#rail { background: %(side)s; border-right: 1px solid %(line)s; }
QToolButton#railButton { background: transparent; border: none; border-radius: 8px; padding: 0; }
QToolButton#railButton:hover { background: %(subtle)s; }
QToolButton#railButton:checked { background: %(accentSoft)s; }
QListWidget#nav { background: %(side)s; border: none; border-bottom: 1px solid %(line)s; }
QListWidget#nav::item { padding: 8px 10px; border-right: 1px solid %(line)s; border-top: 2px solid transparent; color: %(textSoft)s; }
QListWidget#nav::item:hover { background: %(subtle)s; }
QListWidget#nav::item:selected { background: %(page)s; color: %(text)s; border-top: 2px solid %(accent)s; }

QFrame#card { background: %(card)s; border: 1px solid %(line)s; border-radius: 14px; }
QFrame#callout { background: %(callout)s; border: none; border-radius: 14px; }
QFrame#callout QLabel { color: %(calloutText)s; background: transparent; }
QLabel#pageTitle { font-size: 17px; font-weight: 800; }
QLabel#cardTitle { font-size: 11px; font-weight: 700; color: %(textMuted)s; letter-spacing: 1px; }
QLabel#statValue { font-size: 24px; font-weight: 800; }
QLabel#bigValue { font-size: 34px; font-weight: 800; }
QLabel#hugeValue { font-size: 46px; font-weight: 600; }
QLabel#sectionTitle { font-size: 14px; font-weight: 700; }
QLabel#calloutTitle { font-size: 11px; font-weight: 700; letter-spacing: 1px; }
QLabel#muted { color: %(textMuted)s; }
QLabel#problem { color: %(danger)s; }
QLabel { background: transparent; }

QFrame#selectionBar { background: %(dangerSoft)s; border: none; border-radius: 8px; }
QFrame#selectionBar:disabled { background: %(subtle)s; }
QFrame#selectionBar QLabel { font-weight: 600; }
QFrame#selectionBar QLabel:disabled { color: %(textMuted)s; font-weight: 400; }

QDialog#confirm { background: %(card)s; }
QFrame#softBox { background: %(subtle)s; border: 1px solid %(line)s; border-radius: 10px; }
QFrame#dangerBox { background: %(dangerSoft)s; border: none; border-radius: 10px; }
QFrame#lineBelow { border: none; border-bottom: 1px solid %(lineStrong)s; }
QLabel#rowName { font-weight: 700; }
QScrollArea, QWidget#boxInside { background: transparent; border: none; }

QLineEdit, QSpinBox { background: %(card)s; border: 1px solid %(lineStrong)s; border-radius: 8px; padding: 7px 10px; selection-background-color: %(accent)s; }
QLineEdit:focus, QSpinBox:focus { border: 1px solid %(accent)s; }
QPushButton { background: %(button)s; color: %(buttonText)s; border: none; border-radius: 8px; padding: 8px 16px; font-weight: 700; }
QPushButton:hover { background: %(accent)s; color: %(accentText)s; }
QPushButton:disabled { background: %(track)s; color: %(textMuted)s; }
QPushButton#quiet { background: %(card)s; color: %(text)s; border: 1px solid %(lineStrong)s; }
QPushButton#quiet:hover { background: %(subtle)s; color: %(text)s; }
QPushButton#quiet:disabled { background: %(card)s; color: %(textMuted)s; border: 1px solid %(line)s; }
QPushButton#danger { background: %(danger)s; color: %(dangerText)s; border: 1px solid %(danger)s; }
QPushButton#danger:hover, QPushButton#danger:focus { color: %(dangerText)s; border: 1px solid %(text)s; }
QPushButton#danger:disabled { background: %(track)s; color: %(textMuted)s; border: 1px solid %(track)s; }
QPushButton#dangerQuiet { background: %(card)s; color: %(danger)s; border: 1px solid %(danger)s; }
QPushButton#dangerQuiet:hover { background: %(dangerSoft)s; color: %(danger)s; }
QPushButton#dangerQuiet:disabled { background: %(card)s; color: %(textMuted)s; border: 1px solid %(line)s; }
QPushButton#choice { background: %(card)s; color: %(textSoft)s; border: 1px solid %(lineStrong)s; }
QPushButton#choice:hover, QPushButton#choice:focus { background: %(subtle)s; color: %(text)s; border: 1px solid %(textMuted)s; }
QPushButton#choice:checked { background: %(accentSoft)s; color: %(accent)s; border: 1px solid %(accent)s; }
QPushButton#choice:disabled { color: %(textMuted)s; border: 1px solid %(line)s; }
QFrame#callout QPushButton { background: %(calloutText)s; color: #ffffff; }
QFrame#callout QPushButton:disabled { background: %(track)s; color: %(textMuted)s; }

QTableWidget, QTreeWidget, QListWidget { background: %(card)s; border: none; outline: none; alternate-background-color: %(card)s; gridline-color: %(line)s; }
QTableWidget::item, QTreeWidget::item { padding: 4px 6px; border-bottom: 1px solid %(line)s; }
QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected { background: %(accentSoft)s; color: %(text)s; }
QTableWidget::item:hover, QTreeWidget::item:hover { background: %(subtle)s; }
QTableWidget::indicator { width: 16px; height: 16px; border: 2px solid %(textMuted)s; border-radius: 4px; background: %(card)s; }
QTableWidget::indicator:checked { border: 2px solid %(accent)s; background: %(accent)s; }
QHeaderView::section { background: %(card)s; color: %(textMuted)s; border: none; border-bottom: 1px solid %(lineStrong)s; padding: 7px 8px; font-weight: 700; font-size: 11px; }
QListWidget#recent { background: transparent; }
QListWidget#recent::item { padding: 5px 12px; border-bottom: none; }
QTreeWidget#folders { background: transparent; }
QTreeWidget#folders::item { padding: 5px 2px; border-bottom: none; }
QTreeWidget#folders::item:selected { background: %(accentSoft)s; color: %(text)s; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: %(lineStrong)s; border-radius: 4px; min-height: 30px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: %(lineStrong)s; border-radius: 4px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QStatusBar { background: %(side)s; border-top: 1px solid %(line)s; color: %(textSoft)s; }
QProgressBar { background: %(track)s; border: none; border-radius: 4px; max-height: 8px; }
QProgressBar::chunk { background: %(accent)s; border-radius: 4px; }
QSplitter::handle { background: transparent; width: 8px; }
QMessageBox { background: %(page)s; }
QPlainTextEdit { background: %(card)s; border: 1px solid %(line)s; border-radius: 8px; padding: 6px; }
""" % c.__dict__
