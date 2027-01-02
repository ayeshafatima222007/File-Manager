# Small helpers that turn tree data into text and colours for the tables.

import time

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap

from features.organizer import makeRules, folderForType
from features.safeDelete import parentPath

# One colour for each kind of file, the same in every view: (name, light, dark).
# The colour follows the kind and never the position.
kindColors = [
    ("Images", "#f2a33a", "#e09a35"),
    ("Videos", "#5b3fd6", "#8f78ff"),
    ("Music", "#b794f0", "#c9aef5"),
    ("Documents", "#58a84b", "#5aa84e"),
    ("Archives", "#e0559a", "#e0609f"),
    ("Programs", "#2fa8c9", "#35a6c6"),
    ("Code", "#1f7a6d", "#2f9383"),
    ("Other", "#8f8aa8", "#8f8aa8"),
]
folderKind = "Folder"
folderColor = ("#837c9c", "#8f88a8")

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


def placeText(item):
    # The folder that a bin item came from
    if item.originalPath == "":
        return "place not known"
    return parentPath(item.originalPath)


def shortFolder(folder, rootPath):
    # The folder below the open one, like "Videos". The full path would be cut off in a table
    if folder == rootPath:
        return "(top folder)"
    return folder[len(rootPath):].lstrip("/")        # a drive root such as C:/ already ends with a slash


def typeText(node):
    return kindOf(node)


def dateText(node):
    return timeText(node.modified)


def timeText(seconds):
    # A time as a number -> "2026-12-27 14:05". Empty if the number is no real date
    try:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(seconds))
    except (OSError, OverflowError, ValueError):
        return ""
