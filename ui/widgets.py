# Small reusable widgets: a card, a stat card, a label that shortens its text, the bar with the
# selected file and the delete button, and the bar that shows a file's share of the space.

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QStyledItemDelegate,
                             QVBoxLayout)

from features.explorer import formatSize

shareRole = Qt.ItemDataRole.UserRole + 1             # a number from 0 to 1 stored in a cell


def makeCard(name="card"):
    # A rounded white box. Pass "callout" for the yellow one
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


class ShareBarDelegate(QStyledItemDelegate):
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
