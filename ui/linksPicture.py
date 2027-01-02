# The picture of one file and its direct links, drawn with QPainter.
# Left: the files that use it. Middle: the file. Right: the files that it uses.
# placeBoxes makes one list of boxes. Drawing, clicking and the tooltips all use this list,
# so what the user sees and what a click does are always the same.

import math

from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import QToolTip, QWidget

from core.hashMap import HashMap
from features.organizer import countText

mostBoxes = 5                                        # files on each side, without the box "and 7 more"
headingHeight = 22                                   # the room for "Used by 3 files" above the boxes
boxHeight = 26
middleHeight = 40
boxGap = 6
widestBox = 220
arrowRoom = 60                                       # at least this much between two columns
namesInLine = 4                                      # in the tooltip of "and 7 more"


class Box:
    # One rectangle of the picture. node is None for "and 7 more"
    def __init__(self, area, node, text, side, tip, isBoth=False):
        self.area = area                             # QRectF
        self.node = node
        self.text = text                             # already shortened, so it fits
        self.side = side                             # "left", "middle" or "right"
        self.tip = tip
        self.isBoth = isBoth                         # the file uses the middle one and is used by it


class LinksPicture(QWidget):
    fileClicked = pyqtSignal(object)                 # the tree node of the box

    def __init__(self, window):
        super().__init__()
        self.window = window                         # not its colours: the theme button makes new ones
        self.links = None                            # the FileLinks that is shown, or None
        self.shown = None                            # hash map: path -> the name to show
        self.boxes = []
        self.setMinimumHeight(headingHeight + 4 * (boxHeight + boxGap))        # four boxes on a side
        self.setMouseTracking(True)                  # mouse moves also come without a pressed button

    def showFile(self, links, shown):
        # links is the FileLinks of the file, or None for no file. shown comes from shownNames
        self.links = links
        self.shown = shown
        self.placeBoxes()
        self.update()

    # ---------------- where everything is ----------------
    def placeBoxes(self):
        # Work out all boxes from the file and the size of the widget. O(k) for k links
        self.boxes = []
        if self.links is None:
            return
        self.ensurePolished()                        # so the font of the style sheet is known
        width = min(widestBox, (self.width() - 2 * arrowRoom) / 3)
        centre = headingHeight + (self.height() - headingHeight) / 2
        node = self.links.node
        area = QRectF((self.width() - width) / 2, centre - middleHeight / 2, width, middleHeight)
        self.boxes.append(self.makeBox(area, node, "middle", False))
        self.addSide(self.links.usedBy, self.links.uses, "left", 1, width, centre)
        self.addSide(self.links.uses, self.links.usedBy, "right", self.width() - width - 1, width, centre)

    def addSide(self, nodes, others, side, left, width, centre):
        # One column of boxes. others are the files of the other side
        isOther = HashMap()
        for node in others:
            isOther.put(node.path(), True)
        both = []
        single = []
        for node in nodes:
            if isOther.contains(node.path()):
                both.append(node)
            else:
                single.append(node)
        nodes = both + single                        # a file on both sides must not hide in "and 7 more"

        room = int((self.height() - headingHeight) // (boxHeight + boxGap))    # so many boxes fit
        count = len(nodes)
        if count > mostBoxes or count > room:
            count = max(0, min(mostBoxes, room - 1))                           # one place is for "more"
        hidden = len(nodes) - count
        places = count + (1 if hidden > 0 else 0)
        top = centre - (places * (boxHeight + boxGap) - boxGap) / 2
        for i in range(count):
            area = QRectF(left, top + i * (boxHeight + boxGap), width, boxHeight)
            self.boxes.append(self.makeBox(area, nodes[i], side, i < len(both)))
        if hidden > 0:
            area = QRectF(left, top + count * (boxHeight + boxGap), width, boxHeight)
            self.boxes.append(Box(area, None, "and " + str(hidden) + " more", side, self.allNames(nodes)))

    def makeBox(self, area, node, side, isBoth):
        name = self.shown.get(node.path())
        # with folders in the name, the end says the most
        mode = Qt.TextElideMode.ElideLeft if "/" in name else Qt.TextElideMode.ElideMiddle
        text = self.fontMetrics().elidedText(name, mode, int(area.width()) - 16)
        return Box(area, node, text, side, node.path(), isBoth)

    def allNames(self, nodes):
        # Every name of this side, a few in each line
        text = ""
        for i in range(len(nodes)):
            if i > 0:
                text += ",\n" if i % namesInLine == 0 else ", "
            text += self.shown.get(nodes[i].path())
        return text

    def boxAt(self, point):
        # The box under the mouse, or None
        for box in self.boxes:
            if box.area.contains(point):
                return box
        return None

    def canClick(self, box):
        return box is not None and box.node is not None and box.side != "middle"

    # ---------------- the mouse ----------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.placeBoxes()

    def mousePressEvent(self, event):
        box = self.boxAt(event.position())
        if event.button() == Qt.MouseButton.LeftButton and self.canClick(box):
            self.fileClicked.emit(box.node)
            self.showCursor(event.position())        # another picture is under the mouse now

    def mouseDoubleClickEvent(self, event):
        # Without this, the second half of a double click would go one file further
        pass

    def mouseMoveEvent(self, event):
        self.showCursor(event.position())

    def showCursor(self, point):
        if self.canClick(self.boxAt(point)):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.unsetCursor()

    def event(self, event):
        # Qt asks here for the tooltip of the place under the mouse
        if event.type() == QEvent.Type.ToolTip:
            box = self.boxAt(QPointF(event.pos()))
            QToolTip.showText(event.globalPos(), "" if box is None else box.tip, self)
            return True
        return super().event(event)

    # ---------------- drawing ----------------
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        colors = self.window.colors                  # the present ones
        if self.links is None:
            painter.setPen(QColor(colors.textMuted))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "No file is selected.")
            return
        middle = self.boxes[0]
        self.drawHeading(painter, "Used by ", self.links.usedBy, Qt.AlignmentFlag.AlignLeft)
        self.drawHeading(painter, "Uses ", self.links.uses, Qt.AlignmentFlag.AlignRight)
        for side in ["left", "right"]:
            self.drawArrows(painter, middle, side)
        for box in self.boxes:
            self.drawBox(painter, box)

    def drawHeading(self, painter, words, nodes, place):
        text = words + ("no file" if len(nodes) == 0 else countText(len(nodes)))
        painter.setPen(QColor(self.window.colors.textMuted))
        painter.drawText(QRectF(1, 0, self.width() - 2, headingHeight), place, text)

    def drawBox(self, painter, box):
        colors = self.window.colors
        fill, line, text = colors.subtle, colors.lineStrong, colors.text
        if box.side == "middle":
            fill, line, text = colors.accent, colors.accent, colors.accentText
        elif box.isBoth:
            fill, line, text = colors.dangerSoft, colors.danger, colors.danger
        elif box.node is None:
            fill, line, text = colors.card, colors.line, colors.textMuted
        painter.setPen(QPen(QColor(line), 1))
        painter.setBrush(QColor(fill))
        painter.drawRoundedRect(box.area, 7, 7)
        painter.setPen(QColor(text))
        painter.drawText(box.area, Qt.AlignmentFlag.AlignCenter, box.text)

    def drawArrows(self, painter, middle, side):
        # "a uses b" goes from a to b, so every arrow goes from left to right
        boxes = []
        for box in self.boxes:
            if box.side == side:
                boxes.append(box)
        for i in range(len(boxes)):
            box = boxes[i]
            # the arrows share the edge of the middle box, so their heads do not lie on one point
            y = middle.area.top() + (i + 1) * middle.area.height() / (len(boxes) + 1)
            color = self.window.colors.danger if box.isBoth else self.window.colors.textMuted
            if side == "left":
                self.drawArrow(painter, box.area.right(), box.area.center().y(), middle.area.left(), y, color)
            else:
                self.drawArrow(painter, middle.area.right(), y, box.area.left(), box.area.center().y(), color)

    def drawArrow(self, painter, x1, y1, x2, y2, color):
        # A line from (x1, y1) to (x2, y2) with a filled head at the end
        length = math.hypot(x2 - x1, y2 - y1)
        dx = (x2 - x1) / length                      # one step along the line
        dy = (y2 - y1) / length
        backX = x2 - 9 * dx                          # where the head begins
        backY = y2 - 9 * dy
        painter.setPen(QPen(QColor(color), 1.5))
        painter.drawLine(QPointF(x1, y1), QPointF(backX, backY))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        # (-dy, dx) stands at a right angle to the line
        painter.drawPolygon(QPolygonF([QPointF(x2, y2), QPointF(backX - 4 * dy, backY + 4 * dx),
                                       QPointF(backX + 4 * dy, backY - 4 * dx)]))
