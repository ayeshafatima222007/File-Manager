# Small reusable widgets: a card, a stat card, a label that shortens its text, the bar with the
# selected file and the delete button, the bar that shows a file's share of the space, the tables
# of the newer pages, and buttons of which one is chosen.

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import (QAbstractItemView, QButtonGroup, QFrame, QHBoxLayout, QHeaderView, QLabel,
                             QPushButton, QSizePolicy, QStyle, QStyledItemDelegate, QStyleOptionViewItem,
                             QTableWidget, QTableWidgetItem, QVBoxLayout)

from features.explorer import formatSize

shareRole = Qt.ItemDataRole.UserRole + 1             # a number from 0 to 1 stored in a cell


def makeCard(name="card"):
    # A rounded white box. Pass "callout" for the lime one
    frame = QFrame()
    frame.setObjectName(name)
    return frame


class StatCard(QFrame):
    # A small box with a label on top and a big number below
    def __init__(self, title):
        super().__init__()
        self.setObjectName("card")
        self.titleLabel = QLabel(title.upper())
        self.titleLabel.setObjectName("cardTitle")
        self.valueLabel = QLabel("-")
        self.valueLabel.setObjectName("statValue")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(2)
        layout.addWidget(self.titleLabel)
        layout.addWidget(self.valueLabel)

    def setValue(self, text):
        self.valueLabel.setText(text)


class ShortLabel(QLabel):
    # One line of text. If it is too long, dots replace the middle, and the tooltip shows all of it
    def __init__(self, text=""):
        super().__init__()
        self.fullText = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        # Ignored: a long name must not make the window wider
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.showText(text)

    def showText(self, text):
        self.fullText = text
        self.shorten()

    def shorten(self):
        short = self.fontMetrics().elidedText(self.fullText, Qt.TextElideMode.ElideMiddle, self.width())
        self.setText(short)
        self.setToolTip(self.fullText if short != self.fullText else "")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.shorten()                               # there is more or less room now


class SelectionBar(QFrame):
    # Left: what is selected. Right: the red button. The page connects the button
    def __init__(self):
        super().__init__()
        self.setObjectName("selectionBar")
        self.label = ShortLabel()
        self.button = QPushButton("Move to bin")
        self.button.setObjectName("danger")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 6, 6)
        layout.addWidget(self.label, 1)
        layout.addWidget(self.button)
        self.showNode(None)

    def showNode(self, node):
        if node is None:
            self.label.showText("Select a file or folder")
        else:
            self.label.showText(node.name + " selected · " + formatSize(node.size))
        self.setEnabled(node is not None)            # also the label and the button inside


class MarkDelegate(QStyledItemDelegate):
    # Paints the background that markRow gave to a cell. The style sheet would hide it otherwise
    def paint(self, painter, option, index):
        background = index.data(Qt.ItemDataRole.BackgroundRole)
        if background is not None:
            painter.fillRect(option.rect, background)
        super().paint(painter, option, index)


class ShareBarDelegate(MarkDelegate):
    # Draws a thin bar: how big this row is compared with the biggest one
    # It keeps the window and not its colours, because the theme button makes a new Colors object
    def __init__(self, parent, window):
        super().__init__(parent)
        self.window = window

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        share = index.data(shareRole)
        if share is None:
            return
        colors = self.window.colors                  # the present ones
        area = option.rect.adjusted(8, 0, -8, 0)
        height = 6
        top = area.center().y() - height / 2
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(colors.track))
        painter.drawRoundedRect(QRectF(area.left(), top, area.width(), height), 3, 3)
        width = max(share, 0.0) * area.width()
        if share > 0:
            painter.setBrush(QColor(colors.accent))
            painter.drawRoundedRect(QRectF(area.left(), top, max(width, 3.0), height), 3, 3)
        painter.restore()


class TickDelegate(QStyledItemDelegate):
    # The style sheet draws the box: empty, or filled with the accent colour. A style sheet has no
    # tick without a picture file, so the tick is drawn here
    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if index.data(Qt.ItemDataRole.CheckStateRole) != Qt.CheckState.Checked.value:
            return
        cell = QStyleOptionViewItem(option)
        self.initStyleOption(cell, index)            # now the style knows that the cell has a box
        table = option.widget
        box = QRectF(table.style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, cell, table))
        corners = [(0.27, 0.52), (0.44, 0.68), (0.74, 0.34)]                   # parts of the width and height
        points = []
        for x, y in corners:
            points.append(QPointF(box.left() + x * box.width(), box.top() + y * box.height()))
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(table.window().colors.accentText), 2))
        painter.drawPolyline(points)
        painter.restore()


# ---------------- tables ----------------
def makeTable(titles, widths):
    # A table like on the other pages. The first column takes the free room.
    # widths is a list of (column, width) for columns with a fixed width
    table = QTableWidget(0, len(titles))
    table.setHorizontalHeaderLabels(titles)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setShowGrid(False)
    table.setWordWrap(False)
    table.setTextElideMode(Qt.TextElideMode.ElideMiddle)            # the end of a path says the most
    table.verticalHeader().hide()
    table.verticalHeader().setDefaultSectionSize(34)
    table.setMinimumSize(570, 112)                   # every column and two rows, also in the smallest window
    table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    header = table.horizontalHeader()
    header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
    for column, width in widths:
        header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
        table.setColumnWidth(column, width)
    return table


def fillRow(table, row, values, numberColumn):
    # One row of texts. Numbers stand at the right side of their column
    for column in range(len(values)):
        cell = QTableWidgetItem(values[column])
        cell.setToolTip(values[column])              # a long text is cut off in the table
        if column == numberColumn:
            cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        table.setItem(row, column, cell)


def makeTableCard(title, hint, table, buttons):
    # A card with a title, one line of help, the table, and its buttons below
    card = makeCard()
    layout = QVBoxLayout(card)
    layout.setContentsMargins(14, 12, 14, 10)
    top = QHBoxLayout()
    titleLabel = QLabel(title)
    titleLabel.setObjectName("cardTitle")
    hintLabel = QLabel(hint)
    hintLabel.setObjectName("muted")
    top.addWidget(titleLabel)
    top.addStretch()
    top.addWidget(hintLabel)
    layout.addLayout(top)
    layout.addWidget(table)
    row = QHBoxLayout()
    row.addStretch()
    for button in buttons:
        row.addWidget(button)
    layout.addLayout(row)
    return card


def markRow(table, row, color):
    # A coloured background for the whole row, so it is easy to see. The table needs a MarkDelegate
    for column in range(table.columnCount()):
        table.item(row, column).setBackground(QColor(color))


# ---------------- choices ----------------
def makeChoices(parent, texts):
    # Buttons of which exactly one is pressed, at first the first one.
    # group.checkedId() is the place of the pressed button in texts
    group = QButtonGroup(parent)
    for i in range(len(texts)):
        button = QPushButton(texts[i], parent)
        button.setObjectName("choice")
        button.setCheckable(True)
        group.addButton(button, i)
    group.button(0).setChecked(True)
    return group
