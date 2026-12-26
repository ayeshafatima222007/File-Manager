# Small reusable widgets: a card, a stat card, and the bar that shows a file's share of the space.

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QFrame, QLabel, QStyledItemDelegate, QVBoxLayout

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


class ShareBarDelegate(QStyledItemDelegate):
    # Draws a thin bar: how big this row is compared with the biggest one
    def __init__(self, parent, colors):
        super().__init__(parent)
        self.colors = colors

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        share = index.data(shareRole)
        if share is None:
            return
        area = option.rect.adjusted(8, 0, -8, 0)
        height = 6
        top = area.center().y() - height / 2
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.colors.track))
        painter.drawRoundedRect(QRectF(area.left(), top, area.width(), height), 3, 3)
        width = max(share, 0.0) * area.width()
        if share > 0:
            painter.setBrush(QColor(self.colors.accent))
            painter.drawRoundedRect(QRectF(area.left(), top, max(width, 3.0), height), 3, 3)
        painter.restore()
