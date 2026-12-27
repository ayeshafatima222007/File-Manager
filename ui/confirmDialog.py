# The question before a delete, before a rename or a move that breaks links, or before organizing.
# MainWindow.askUser opens it. Cancel is the default, so Enter, Escape and closing the
# window change nothing.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QLayout, QPushButton, QScrollArea,
                             QVBoxLayout, QWidget)

from ui.widgets import ShortLabel, makeCard

rowHeight = 30                                       # of one line in a box
textWidth = 512
mostRows = 6                                         # a box with more rows than this scrolls


class ConfirmDialog(QDialog):
    def __init__(self, parent, title, message, items, warnings, yesText, isDanger=True):
        # items is a list of (name, folder, sizeText). warnings is a list of lines.
        # isDanger makes the yes button red
        super().__init__(parent)
        self.setObjectName("confirm")
        self.setWindowTitle(title)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)    # exactly as high as needed

        small = QLabel("CONFIRMATION REQUIRED")
        small.setObjectName("cardTitle")
        layout.addWidget(small)
        titleLabel = ShortLabel(title)
        titleLabel.setObjectName("pageTitle")
        layout.addWidget(titleLabel)
        messageLabel = QLabel(message)
        messageLabel.setWordWrap(True)
        messageLabel.setFixedWidth(textWidth)        # this also decides how wide the dialog is
        layout.addWidget(messageLabel)

        rows = []
        for name, folder, sizeText in items:
            rows.append(makeItemRow(name, folder, sizeText))
        for row in rows[:-1]:
            row.setObjectName("lineBelow")           # a thin line between two rows
        self.itemBox = makeBox("softBox", rows)
        layout.addWidget(self.itemBox)

        self.warningBox = None
        if len(warnings) > 0:
            lines = []
            for line in warnings:
                lines.append(ShortLabel(line))
            self.warningBox = makeBox("dangerBox", lines)
            layout.addWidget(self.warningBox)

        self.cancelButton = QPushButton("Cancel")
        self.cancelButton.setObjectName("quiet")
        self.cancelButton.clicked.connect(self.reject)
        self.yesButton = QPushButton(yesText)
        if isDanger:
            self.yesButton.setObjectName("danger")
        self.yesButton.clicked.connect(self.accept)
        self.yesButton.setAutoDefault(False)         # Enter never presses this one
        self.cancelButton.setDefault(True)
        self.cancelButton.setFocus()
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.cancelButton)
        buttons.addWidget(self.yesButton)
        layout.addLayout(buttons)


def makeItemRow(name, folder, sizeText):
    row = QFrame()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(12)
    nameLabel = ShortLabel(name)
    nameLabel.setObjectName("rowName")
    folderLabel = ShortLabel(folder)
    folderLabel.setObjectName("muted")
    layout.addWidget(nameLabel, 1)                   # these two share the room equally
    layout.addWidget(folderLabel, 1)
    layout.addWidget(QLabel(sizeText))
    return row


def makeBox(name, rows):
    # A rounded box with one row under the other. It scrolls if there are many
    inside = QWidget()
    inside.setObjectName("boxInside")
    column = QVBoxLayout(inside)
    column.setContentsMargins(0, 0, 0, 0)
    column.setSpacing(0)
    for row in rows:
        row.setFixedHeight(rowHeight)
        column.addWidget(row)
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setFixedHeight(min(len(rows), mostRows) * rowHeight)
    area.setWidget(inside)
    box = makeCard(name)
    layout = QVBoxLayout(box)
    layout.setContentsMargins(12, 6, 12, 6)
    layout.addWidget(area)
    return box
