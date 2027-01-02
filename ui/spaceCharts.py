# The three drawings of the Overview page: the petals (one for each type of file), the blocks
# (one for each subfolder), and the strip in the lime box. They only draw what they are given.

from math import atan2, cos, degrees, hypot, radians, sin, sqrt

from PyQt6.QtCore import QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from features.explorer import formatSize
from ui.display import colorOf

gapDegrees = 6                                       # between two petals
blockGap = 4
smallestShare = 0.01                                 # a smaller part would only be a line or a dot


def readableOn(color):
    # Dark or white text, whichever is easier to read on this colour
    c = QColor(color)
    brightness = (c.red() * 299 + c.green() * 587 + c.blue() * 114) / 1000
    return "#161214" if brightness > 130 else "#ffffff"


def percentText(part, whole):
    if whole <= 0:
        return "0%"
    share = part * 100 / whole
    return "<0.1%" if 0 < share < 0.1 else str(round(share, 1)) + "%"


class PetalChart(QWidget):
    # Every type gets the same angle. The area of its petal shows how much space it uses
    kindClicked = pyqtSignal(str)

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.types = []                              # TypeShare, biggest first
        self.total = 0
        self.setMinimumSize(300, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)

    def showTypes(self, types, total):
        self.types = types
        self.total = total
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()

    def rings(self):
        # Centre, and the radius of the hole, of the biggest petal, and of the grey ring
        outer = min(self.width(), self.height()) / 2 - 2
        return QPointF(self.width() / 2, self.height() / 2), outer * 0.27, outer * 0.74, outer

    def petalRadius(self, share):
        # So that the area, and not the length, belongs to the size
        centre, hole, biggest, outer = self.rings()
        most = self.types[0].size
        part = share.size / most if most > 0 else 0
        return max(sqrt(hole ** 2 + part * (biggest ** 2 - hole ** 2)), hole + 7)

    def kindAt(self, point):
        centre, hole, biggest, outer = self.rings()
        x, y = point.x() - centre.x(), centre.y() - point.y()
        if len(self.types) == 0 or not hole <= hypot(x, y) <= outer:
            return None
        step = 360 / len(self.types)
        fromTop = (90 - degrees(atan2(y, x)) + step / 2) % 360       # clockwise, the first petal is at the top
        return self.types[min(int(fromTop // step), len(self.types) - 1)]

    def mouseMoveEvent(self, event):
        share = self.kindAt(event.position())
        if share is None:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.setToolTip("")
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor)
            self.setToolTip(share.kind + ": " + formatSize(share.size) + " in " + str(len(share.files)) + " files")

    def mousePressEvent(self, event):
        share = self.kindAt(event.position())
        if share is not None and event.button() == Qt.MouseButton.LeftButton:
            self.kindClicked.emit(share.kind)

    def petal(self, centre, inner, outer, middle, span):
        # A piece of a ring. middle is the angle of its middle, counter-clockwise from the right
        big = QRectF(centre.x() - outer, centre.y() - outer, 2 * outer, 2 * outer)
        small = QRectF(centre.x() - inner, centre.y() - inner, 2 * inner, 2 * inner)
        # the gap has the same width inside and outside, so the inner arc is shorter
        innerSpan = max(span - gapDegrees * (outer / inner - 1) * 0.35, span * 0.45)
        path = QPainterPath()
        path.arcMoveTo(big, middle - span / 2)
        path.arcTo(big, middle - span / 2, span)
        path.arcTo(small, middle + innerSpan / 2, -innerSpan)
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        colors = self.window.colors
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        centre, hole, biggest, outer = self.rings()
        count = len(self.types)
        if count > 0:
            step = 360 / count
            span = step - gapDegrees
            for i in range(count):
                share = self.types[i]
                middle = 90 - i * step
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(colors.track))
                painter.drawPath(self.petal(centre, hole, outer, middle, span))
                color = QColor(colorOf(share.kind, colors.isDark))
                painter.setBrush(color)
                # a line of the same colour with round corners makes the petal round
                painter.setPen(QPen(color, 8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                painter.drawPath(self.petal(centre, hole + 4, self.petalRadius(share) - 4, middle, max(span - 4, 2)))
                place = centre + QPointF(cos(radians(middle)), -sin(radians(middle))) * outer * 0.87
                self.writeTwoLines(painter, place, formatSize(share.size), share.kind, colors, 9)
        self.writeTwoLines(painter, centre, formatSize(self.total), "TOTAL", colors, 10)
        painter.end()

    def writeTwoLines(self, painter, place, first, second, colors, points):
        font = QFont(self.font())
        font.setPixelSize(points + 3)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor(colors.text))
        painter.drawText(QRectF(place.x() - 60, place.y() - 16, 120, 16), Qt.AlignmentFlag.AlignCenter, first)
        font.setPixelSize(points + 2)
        font.setBold(False)
        painter.setFont(font)
        painter.setPen(QColor(colors.textSoft))
        painter.drawText(QRectF(place.x() - 60, place.y(), 120, 15), Qt.AlignmentFlag.AlignCenter, second)


class FolderBlocks(QWidget):
    # The area of a block shows the size of a subfolder. Parts below 1% have no block:
    # the table beside the blocks has all of them
    folderClicked = pyqtSignal(object)

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.parts = []                              # Part, biggest first, only those with a block
        self.total = 0
        self.setMinimumSize(300, 220)
        self.setMouseTracking(True)

    def showParts(self, parts, total):
        self.parts = []
        for part in parts:
            if part.size >= total * smallestShare:
                self.parts.append(part)
        self.total = total
        self.update()

    def areas(self):
        # Cut the free area again and again along its longer side: each time the next parts
        # that are about half of the rest go on one side. O(k log k) on average for k blocks
        result = []
        self.divide(0, len(self.parts), QRectF(0, 0, self.width(), self.height()), result)
        return result

    def divide(self, start, end, area, result):
        if end - start == 0:
            return
        if end - start == 1:
            result.append((self.parts[start], area.adjusted(0, 0, -blockGap, -blockGap)))
            return
        total = 0
        for i in range(start, end):
            total += self.parts[i].size
        cut = start + 1
        first = self.parts[start].size
        while cut < end - 1 and first + self.parts[cut].size <= total / 2:
            first += self.parts[cut].size
            cut += 1
        part = first / total
        if area.width() >= area.height():
            middle = area.width() * part
            one = QRectF(area.left(), area.top(), middle, area.height())
            two = QRectF(area.left() + middle, area.top(), area.width() - middle, area.height())
        else:
            middle = area.height() * part
            one = QRectF(area.left(), area.top(), area.width(), middle)
            two = QRectF(area.left(), area.top() + middle, area.width(), area.height() - middle)
        self.divide(start, cut, one, result)
        self.divide(cut, end, two, result)

    def partAt(self, point):
        for part, area in self.areas():
            if area.contains(point):
                return part
        return None

    def mouseMoveEvent(self, event):
        part = self.partAt(event.position())
        canOpen = part is not None and part.node is not None
        self.setCursor(Qt.CursorShape.PointingHandCursor if canOpen else Qt.CursorShape.ArrowCursor)
        if part is None:
            self.setToolTip("")
        else:
            text = part.name + ": " + formatSize(part.size) + ", " + percentText(part.size, self.total)
            self.setToolTip(text + (". Most of it: " + part.kind if part.kind != "" else ""))

    def mousePressEvent(self, event):
        part = self.partAt(event.position())
        if part is not None and part.node is not None and event.button() == Qt.MouseButton.LeftButton:
            self.folderClicked.emit(part.node)

    def paintEvent(self, event):
        colors = self.window.colors
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for part, area in self.areas():
            color = colorOf(part.kind, colors.isDark) if part.kind != "" else colors.lineStrong
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            painter.drawRoundedRect(area, 6, 6)
            if area.width() < 50 or area.height() < 24:
                continue                             # no room for a text. The tooltip has it
            painter.setPen(QColor(readableOn(color)))
            font = QFont(self.font())
            font.setPixelSize(13)
            font.setBold(True)
            painter.setFont(font)
            inside = area.adjusted(10, 6, -8, -4)
            name = painter.fontMetrics().elidedText(part.name, Qt.TextElideMode.ElideRight, int(inside.width()))
            painter.drawText(inside, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, name)
            if area.height() >= 44 and area.width() >= 70:
                font.setPixelSize(12)
                font.setBold(False)
                painter.setFont(font)
                painter.drawText(inside.adjusted(0, 18, 0, 0), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                                 formatSize(part.size))
        painter.end()


class TickStrip(QWidget):
    # Thin lines. The dark ones are the part of the space that can be freed
    lineCount = 32

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.share = 0.0                             # from 0 to 1
        self.setFixedHeight(18)

    def setShare(self, share):
        self.share = share
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        dark = round(self.share * self.lineCount)
        if self.share > 0:
            dark = max(dark, 1)
        for i in range(self.lineCount):
            color = QColor(self.window.colors.calloutText)
            color.setAlpha(255 if i < dark else 70)
            painter.fillRect(QRectF(i * 5, 0, 2, self.height()), color)
        painter.end()
