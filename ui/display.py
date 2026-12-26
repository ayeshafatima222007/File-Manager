# Small helpers that turn tree data into text and colours for the tables.

import time

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap

from features.organizer import makeRules, folderForType

# One colour for each kind of file, the same in every view: (name, light, dark).
# The colour follows the kind and never the position.
kindColors = [
    ("Images", "#d1105a", "#d92b68"),
    ("Videos", "#e89c00", "#c98500"),
    ("Music", "#ee7fb0", "#d55181"),
    ("Documents", "#6b3fa0", "#9078e0"),
    ("Archives", "#e8613c", "#d95926"),
    ("Programs", "#0a8bb5", "#1a91ba"),
    ("Code", "#4f8a2b", "#3f8f2a"),
    ("Other", "#a8a29a", "#a39c9e"),
]
folderKind = "Folder"
folderColor = ("#8a8178", "#8f867c")

typeRules = makeRules()                              # extension -> kind, built once


def kindOf(node):
    # "Folder", or the kind of file the organizer would put it in, like "Images"
    if node.isFolder:
        return folderKind
    return folderForType(typeRules, node.name)


def colorOf(kind, isDark):
    pair = folderColor
    for name, light, dark in kindColors:
        if name == kind:
            pair = (light, dark)
    return pair[1] if isDark else pair[0]


def dotIcon(color):
    # A small round colour dot for the name column
    pixmap = QPixmap(14, 14)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(color))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, 10, 10)
    painter.end()
    return QIcon(pixmap)


def typeText(node):
    return kindOf(node)


def dateText(node):
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(node.modified))
    except (OSError, OverflowError, ValueError):
        return ""
