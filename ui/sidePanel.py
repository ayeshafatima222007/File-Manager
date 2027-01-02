# The left side of the window: the scanned folder with its buttons, the tree of all folders,
# and the recent files. The narrow strip beside it has one picture button for each page.

from PyQt6.QtCore import QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (QButtonGroup, QHeaderView, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                             QWidget)

from features.explorer import formatSize, isInside

nodeRole = Qt.ItemDataRole.UserRole
pictureFont = "Segoe MDL2 Assets"                    # Windows 10 and 11 have it
# page title -> its picture in that font
pictures = [("Overview", 0xEB05), ("Explorer", 0xE8FD), ("Space and duplicates", 0xE8C8),
            ("Cleanup Advisor", 0xE945), ("Links", 0xE71B), ("Organize", 0xE8F1),
            ("Sort comparison", 0xE8CB), ("Bin and history", 0xE74D)]


def pictureIcon(code, letter, color, size=16):
    # A sign of the picture font. Without that font it is the letter
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    hasFont = code is not None and pictureFont in QFontDatabase.families()
    font = QFont(pictureFont) if hasFont else QFont()
    font.setPixelSize(size - 1)
    painter = QPainter(pixmap)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, chr(code) if hasFont else letter)
    painter.end()
    return QIcon(pixmap)


def folderIcon(color, size=14):
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawRoundedRect(QRectF(1, 2, 6, 4), 1.5, 1.5)
    painter.drawRoundedRect(QRectF(1, 3.5, size - 2, size - 5.5), 1.5, 1.5)
    painter.end()
    return QIcon(pixmap)


def logoPixmap(colors, size=20):
    # A rounded square in the accent colour with a lime dot
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(colors.accent))
    painter.drawRoundedRect(QRectF(0, 0, size, size), 5, 5)
    painter.setBrush(QColor(colors.callout))
    painter.drawEllipse(QRectF(size * 0.28, size * 0.28, size * 0.44, size * 0.44))
    painter.end()
    return pixmap


class PageStrip(QWidget):
    # One picture button for each page, in the order of the tabs
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setObjectName("rail")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setFixedWidth(46)
        self.titles = []
        self.group = QButtonGroup(self)
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(5, 10, 5, 10)
        self.column.setSpacing(4)
        self.column.addStretch()

    def addPage(self, title):
        button = QToolButton()
        button.setObjectName("railButton")
        button.setCheckable(True)
        button.setToolTip(title)
        button.setAccessibleName(title)
        button.setFixedSize(36, 36)
        button.setIconSize(QSize(18, 18))
        place = len(self.titles)
        self.titles.append(title)
        self.group.addButton(button, place)
        button.clicked.connect(lambda checked=False: self.window.nav.setCurrentRow(place))
        self.column.insertWidget(place, button)
        self.paintButton(place)

    def paintButton(self, place):
        title = self.titles[place]
        code = None
        for name, sign in pictures:
            if name == title:
                code = sign
        colors = self.window.colors
        color = colors.accent if self.group.button(place).isChecked() else colors.textSoft
        self.group.button(place).setIcon(pictureIcon(code, title[:1], color, 18))

    def showPage(self, place):
        if self.group.button(place) is not None:
            self.group.button(place).setChecked(True)
        self.refresh()

    def refresh(self):
        for place in range(len(self.titles)):
            self.paintButton(place)


class FolderTree(QTreeWidget):
    # Only folders. The inside of a folder is filled in when it is opened, so a scan with
    # thousands of folders does not make thousands of rows
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.opened = []                             # nodes of the open rows
        self.filling = False
        self.setObjectName("folders")
        self.setColumnCount(2)
        self.setHeaderHidden(True)
        self.setIndentation(14)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.setColumnWidth(1, 74)
        self.setMinimumHeight(90)
        self.itemExpanded.connect(self.rowOpened)
        self.itemCollapsed.connect(self.rowClosed)
        self.itemClicked.connect(lambda item, column: self.openLater(item.data(0, nodeRole)))

    def openLater(self, node):
        # Opening makes all rows again, and Qt still needs the clicked row until the click is over
        QTimer.singleShot(0, lambda: self.window.goToFolder(node))

    def refresh(self):
        # Make the rows again. Open rows stay open, and the way to the present folder is opened
        explorer = self.window.state.explorer
        self.filling = True
        self.clear()
        kept = []
        for node in self.opened:
            if explorer.root is not None and isInside(node, explorer.root):
                kept.append(node)
        node = explorer.current.parent if explorer.current is not None else None
        while node is not None:
            if not self.isIn(kept, node):
                kept.append(node)
            node = node.parent
        if explorer.root is not None and not self.isIn(kept, explorer.root) and not self.isIn(self.opened, explorer.root):
            kept.append(explorer.root)               # a new scan starts with the first level open
        self.opened = kept
        if explorer.root is not None:
            self.icon = folderIcon(self.window.colors.textMuted)
            self.addRow(explorer.root, None)
        self.filling = False

    def isIn(self, nodes, node):
        for other in nodes:
            if other is node:
                return True
        return False

    def addRow(self, node, parent):
        name = node.name.rstrip("/").split("/")[-1] if parent is None else node.name
        item = QTreeWidgetItem([name, formatSize(node.size)])
        item.setData(0, nodeRole, node)
        item.setIcon(0, self.icon)
        item.setToolTip(0, node.path())
        item.setTextAlignment(1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        item.setForeground(1, QColor(self.window.colors.textMuted))
        if parent is None:
            self.addTopLevelItem(item)
        else:
            parent.addChild(item)
        if node is self.window.state.explorer.current:
            self.setCurrentItem(item)
        for child in node.children:
            if child.isFolder:
                item.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)
                break
        if self.isIn(self.opened, node):
            self.fillRow(item)
            item.setExpanded(True)

    def fillRow(self, item):
        if item.childCount() == 0:
            for child in item.data(0, nodeRole).children:
                if child.isFolder:
                    self.addRow(child, item)

    def rowOpened(self, item):
        if self.filling:
            return
        self.opened.append(item.data(0, nodeRole))
        self.fillRow(item)

    def rowClosed(self, item):
        if self.filling:
            return
        kept = []
        for node in self.opened:
            if node is not item.data(0, nodeRole):
                kept.append(node)
        self.opened = kept

    def drawRow(self, painter, option, index):
        # Under each folder a line: its part of the scanned folder
        super().drawRow(painter, option, index)
        item = self.itemFromIndex(index)
        root = self.window.state.explorer.root
        node = item.data(0, nodeRole) if item is not None else None
        if node is None or root is None or root.size <= 0 or node.size <= 0:
            return
        area = option.rect
        width = max((self.viewport().width() - 12) * node.size / root.size, 2)
        color = QColor(self.window.colors.accent)
        color.setAlpha(255 if node is self.window.state.explorer.current else 110)
        painter.fillRect(QRectF(4, area.bottom() - 1, width, 1.5), color)
