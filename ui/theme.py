# The look of the window: colours and the Qt style sheet.
# Warm neutral background, one strong accent, a yellow "can be freed" callout.
# The colours follow the style of LionOrganizer, the reference project.


class Colors:
    def __init__(self, isDark):
        self.isDark = isDark
        if isDark:
            self.page = "#1a1619"
            self.side = "#141113"
            self.card = "#231e21"
            self.subtle = "#2b2428"
            self.line = "#2c2529"
            self.lineStrong = "#3a3135"
            self.text = "#f3ece2"
            self.textSoft = "#c2b8ad"
            self.textMuted = "#8f867c"
            self.accent = "#e0306f"
            self.accentSoft = "#3a1a28"
            self.track = "#322a2e"
            self.danger = "#e66767"
            self.dangerSoft = "#3a2224"
            self.dangerText = "#161214"              # on the red button. White is hard to read here
            self.button = "#f3ece2"
            self.buttonText = "#161214"
        else:
            self.page = "#fbf8f3"
            self.side = "#f4f0e9"
            self.card = "#fffdf9"
            self.subtle = "#f1ece4"
            self.line = "#e7e1d7"
            self.lineStrong = "#d6cdc0"
            self.text = "#161214"
            self.textSoft = "#5a524c"
            self.textMuted = "#7c736a"
            self.accent = "#c8104f"
            self.accentSoft = "#f9e1ea"
            self.track = "#ece5da"
            self.danger = "#c8302a"
            self.dangerSoft = "#f9e4e0"
            self.dangerText = "#ffffff"
            self.button = "#161214"
            self.buttonText = "#fffdf9"
        self.yellow = "#f4a30c"                      # the same in both themes
        self.yellowText = "#161214"


def styleSheet(c):
    return """
QMainWindow, QDialog { background: %(page)s; }
QWidget { color: %(text)s; font-family: "Plus Jakarta Sans", "Segoe UI", sans-serif; font-size: 13px; }
QToolTip { background: %(card)s; color: %(text)s; border: 1px solid %(lineStrong)s; padding: 4px; }

QToolBar { background: %(page)s; border: none; border-bottom: 1px solid %(line)s; padding: 6px 10px; spacing: 6px; }
QToolButton { background: %(card)s; border: 1px solid %(lineStrong)s; border-radius: 8px; padding: 6px 14px; font-weight: 600; }
QToolButton:hover { background: %(subtle)s; }
QToolButton:disabled { color: %(textMuted)s; background: %(page)s; border-color: %(line)s; }
QToolButton#primary { background: %(button)s; color: %(buttonText)s; border-color: %(button)s; }

QWidget#sidebar { background: %(side)s; border-right: 1px solid %(line)s; }
QLabel#brand { font-size: 16px; font-weight: 800; padding: 18px 16px 2px 16px; }
QLabel#brandSub { color: %(textMuted)s; font-size: 11px; padding: 0 16px 14px 16px; }
QListWidget#nav { background: transparent; border: none; outline: none; padding: 4px 8px; }
QListWidget#nav::item { padding: 9px 12px; border-radius: 8px; margin: 1px 0; color: %(textSoft)s; font-weight: 600; }
QListWidget#nav::item:hover { background: %(subtle)s; }
QListWidget#nav::item:selected { background: %(accentSoft)s; color: %(accent)s; }

QFrame#card { background: %(card)s; border: 1px solid %(line)s; border-radius: 14px; }
QFrame#callout { background: %(yellow)s; border: none; border-radius: 14px; }
QFrame#callout QLabel { color: %(yellowText)s; background: transparent; }
QLabel#pageTitle { font-size: 17px; font-weight: 800; }
QLabel#cardTitle { font-size: 11px; font-weight: 700; color: %(textMuted)s; letter-spacing: 1px; }
QLabel#statValue { font-size: 24px; font-weight: 800; }
QLabel#bigValue { font-size: 34px; font-weight: 800; }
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
QPushButton:hover { background: %(accent)s; color: #ffffff; }
QPushButton:disabled { background: %(track)s; color: %(textMuted)s; }
QPushButton#quiet { background: %(card)s; color: %(text)s; border: 1px solid %(lineStrong)s; }
QPushButton#quiet:hover { background: %(subtle)s; color: %(text)s; }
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
QFrame#callout QPushButton { background: %(yellowText)s; color: #ffffff; }
QFrame#callout QPushButton:disabled { background: %(track)s; color: %(textMuted)s; }

QTableWidget, QTreeWidget, QListWidget { background: %(card)s; border: none; outline: none; alternate-background-color: %(card)s; gridline-color: %(line)s; }
QTableWidget::item, QTreeWidget::item { padding: 4px 6px; border-bottom: 1px solid %(line)s; }
QTableWidget::item:selected, QTreeWidget::item:selected, QListWidget::item:selected { background: %(accentSoft)s; color: %(text)s; }
QTableWidget::item:hover, QTreeWidget::item:hover { background: %(subtle)s; }
QTableWidget::indicator { width: 16px; height: 16px; border: 2px solid %(textMuted)s; border-radius: 4px; background: %(card)s; }
QTableWidget::indicator:checked { border: 2px solid %(accent)s; background: %(accent)s; }
QHeaderView::section { background: %(card)s; color: %(textMuted)s; border: none; border-bottom: 1px solid %(lineStrong)s; padding: 7px 8px; font-weight: 700; font-size: 11px; }
QListWidget#recent::item { padding: 8px 10px; border-radius: 8px; border-bottom: none; }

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
