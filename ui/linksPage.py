# Feature 7: which files link to each other, the loops, and a safe order for deleting.
# This page only reads. It shows data and calls the functions in features/.

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QHBoxLayout, QHeaderView, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from core.hashMap import HashMap
from features.dependencyCheck import (findCycles, formatWarning, joinNames, safeDeleteOrder, showLinks,
                                      shownNames)
from features.organizer import countText
from features.safeDelete import parentPath
from ui.display import colorOf, dotIcon, kindOf, shortFolder
from ui.linksPicture import LinksPicture
from ui.widgets import MarkDelegate, ShortLabel, fillRow, makeCard, makeTable, makeTableCard, markRow

orderColumn, nameColumn, folderColumn, usesColumn, usedByColumn, noteColumn = 0, 1, 2, 3, 4, 5
mostLoops = 3                                        # in the line of text above the table
mostNames = 5                                        # of one loop in this line


class LinksResult:
    # Everything the page shows. collectLinks fills it in the worker thread
    def __init__(self):
        self.graph = None                            # to see later if the result is still right
        self.rootPath = ""
        self.order = []                              # nodes: the safe order for deleting
        self.stuck = []                              # nodes in a loop, and nodes that a loop needs
        self.loops = []                              # lists of nodes
        self.loopOf = HashMap()                      # path -> number of its loop, from 1
        self.linksOf = HashMap()                     # path -> FileLinks
        self.unread = 0                              # how many files could not be read


def collectLinks(state):
    # Runs in the worker thread, so it never touches a widget
    result = LinksResult()
    result.order, result.stuck = safeDeleteOrder(state)          # builds the graph if needed
    result.graph = state.links.graph
    result.rootPath = state.explorer.root.path()
    result.unread = len(state.links.problems)
    result.loops = findCycles(state)
    for i in range(len(result.loops)):
        for node in result.loops[i]:
            result.loopOf.put(node.path(), i + 1)
    for node in result.order + result.stuck:
        result.linksOf.put(node.path(), showLinks(state, node))
    return result


class LinksPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.result = None                           # the LinksResult that is shown, or None
        self.nodes = []                              # the node of every row
        self.rowOf = HashMap()                       # path -> row
        self.selected = None                         # the node of the selected row, or None
        self.wasDropped = False                      # True if there was a result, but it is not right any more
        self.findButton = QPushButton("Find links")
        self.messageLabel = ShortLabel()             # the loops, or what to do now
        self.messageLabel.setObjectName("rowName")
        self.unreadLabel = QLabel("")
        self.unreadLabel.setObjectName("problem")
        self.table = makeTable(["ORDER", "FILE", "FOLDER", "USES", "USED BY", "NOTE"],
                               [(0, 62), (3, 54), (4, 72), (5, 118)])
        for column in [nameColumn, folderColumn]:    # these two share the free room
            self.table.horizontalHeader().setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        self.table.setItemDelegate(MarkDelegate(self.table))
        self.picture = LinksPicture(window)
        self.breaksBox = QPlainTextEdit()            # what breaks if the selected file goes
        self.breaksBox.setReadOnly(True)
        self.breaksBox.setMinimumHeight(48)
        self.buildLayout()
        self.findButton.clicked.connect(self.findClicked)
        self.table.itemSelectionChanged.connect(self.rowSelected)
        self.picture.fileClicked.connect(self.selectFile)

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        top = QHBoxLayout()
        title = QLabel("Links")
        title.setObjectName("pageTitle")
        top.addWidget(title)
        hint = QLabel("For the whole scanned folder, not only the open one.")
        hint.setObjectName("muted")
        top.addWidget(hint)
        top.addStretch()
        top.addWidget(self.findButton)
        layout.addLayout(top)
        layout.addWidget(self.messageLabel)
        layout.addWidget(self.unreadLabel)
        layout.addWidget(makeTableCard("SAFE ORDER", "Delete 1, 2, 3 and so on: no file that is left "
                                       "loses a file it needs.", self.table, []), 1)
        card = makeCard()
        inside = QVBoxLayout(card)
        inside.setContentsMargins(14, 10, 14, 10)
        inside.setSpacing(6)
        inside.addWidget(self.picture, 2)
        breaksTitle = QLabel("WHAT BREAKS IF THIS FILE IS DELETED")
        breaksTitle.setObjectName("cardTitle")
        inside.addWidget(breaksTitle)
        inside.addWidget(self.breaksBox, 1)
        layout.addWidget(card, 2)

    # ---------------- showing ----------------
    def refresh(self):
        # It also runs after a failed job and after the theme button. Then the result stays
        self.findButton.setEnabled(self.window.state.explorer.root is not None)
        if self.result is not None and not self.resultFits():
            self.setResult(None)
            self.wasDropped = True
        self.showResult()

    def resultFits(self):
        # True if nothing changed since the result was made. O(1).
        # Every change sets isReady to False. Another job can build the graph again and set it
        # back to True, but that makes a new Graph object, so we also compare with "is"
        state = self.window.state
        root = state.explorer.root
        return (root is not None and state.links.isReady and state.links.graph is self.result.graph
                and root.path() == self.result.rootPath)

    def setResult(self, result):
        # Keep a new result, or None, and choose its first file
        self.result = result
        self.nodes = [] if result is None else result.order + result.stuck
        self.rowOf = HashMap()
        for row in range(len(self.nodes)):
            self.rowOf.put(self.nodes[row].path(), row)
        self.selected = self.nodes[0] if len(self.nodes) > 0 else None

    def showResult(self):
        # Fill the page from self.result and self.selected
        self.messageLabel.showText(self.messageText())
        unread = 0 if self.result is None else self.result.unread
        self.unreadLabel.setText(countText(unread) + " could not be read, so links may be missing.")
        self.unreadLabel.setVisible(unread > 0)
        self.fillTable()
        self.showSelected()

    def messageText(self):
        if self.window.state.explorer.root is None:
            return "Choose a folder first."
        if self.result is None:
            return "Press Find links again." if self.wasDropped else \
                "Press Find links to see which files link to each other."
        if len(self.nodes) == 0:
            return "No links found: no file here links to another one."
        if len(self.result.loops) == 0:
            return "No loops found."
        return self.loopsText()

    def loopsText(self):
        # "Loop 1: loop_a.py, loop_b.py". Only the first loops, and only the first names of each
        loops = self.result.loops[:mostLoops]
        nodes = []
        for loop in loops:
            nodes += loop[:mostNames]
        shown = shownNames(self.window.state, nodes)
        parts = []
        for i in range(len(loops)):
            text = "Loop " + str(i + 1) + ": " + joinNames(shown, loops[i][:mostNames])
            if len(loops[i]) > mostNames:
                text += " and " + str(len(loops[i]) - mostNames) + " more"
            parts.append(text)
        hidden = len(self.result.loops) - len(loops)
        if hidden > 0:
            parts.append("and " + str(hidden) + (" more loop" if hidden == 1 else " more loops"))
        return "  ·  ".join(parts)

    def fillTable(self):
        # Selecting a row in the code sends the same signal as a click. So no signals while we fill
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.nodes))
        for row in range(len(self.nodes)):
            self.fillFile(row, self.nodes[row])
        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)
        if self.selected is not None:
            self.table.setCurrentCell(self.rowOf.get(self.selected.path()), nameColumn)
        self.table.blockSignals(False)

    def fillFile(self, row, node):
        colors = self.window.colors
        path = node.path()
        links = self.result.linksOf.get(path)
        number = str(row + 1) if row < len(self.result.order) else "-"
        folder = parentPath(path)
        note = self.noteText(row, path)
        fillRow(self.table, row, [number, node.name, shortFolder(folder, self.result.rootPath), str(len(links.uses)),
                                  str(len(links.usedBy)), note], -1)
        for column in [orderColumn, usesColumn, usedByColumn]:
            self.table.item(row, column).setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.item(row, folderColumn).setToolTip(folder)
        self.table.item(row, nameColumn).setIcon(dotIcon(colorOf(kindOf(node), colors.isDark)))
        if self.result.loopOf.contains(path):
            markRow(self.table, row, colors.dangerSoft)
            self.table.item(row, noteColumn).setForeground(QColor(colors.danger))

    def noteText(self, row, path):
        # Not every stuck file is in a loop: some are only used by one
        if self.result.loopOf.contains(path):
            return "in loop " + str(self.result.loopOf.get(path))
        if row >= len(self.result.order):
            return "a loop needs it"
        return ""

    def showSelected(self):
        # The picture and the lines under it. The graph is ready here, so no file is read
        if self.selected is None:
            self.picture.showFile(None, None)
            self.breaksBox.setPlainText("")
            return
        state = self.window.state
        links = self.result.linksOf.get(self.selected.path())
        self.picture.showFile(links, shownNames(state, [self.selected] + links.uses + links.usedBy))
        lines = formatWarning(state, self.selected)
        if len(links.usedBy) == 0:                   # lines can still say that some files were not read
            lines.insert(0, "Nothing breaks if this file is deleted.")
        self.breaksBox.setPlainText("\n".join(lines))

    # ---------------- the user acts ----------------
    def findClicked(self):
        try:
            state = self.window.state
            if state.explorer.root is None:
                self.window.showError("Choose a folder first.")
                return
            self.window.runInBackground("Finding links ...", lambda: collectLinks(state), self.found)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def found(self, result):
        self.setResult(result)
        self.wasDropped = False
        self.showResult()

    def rowSelected(self):
        # The user selected a row, or selectFile did it
        try:
            if self.result is None or not self.resultFits():
                self.refresh()                       # never ask the backend with an old result
                return
            isSelected = len(self.table.selectedItems()) > 0
            self.selected = self.nodes[self.table.currentRow()] if isSelected else None
            self.showSelected()
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def selectFile(self, node):
        # A click on a box of the picture. Selecting the row does the rest
        self.table.setCurrentCell(self.rowOf.get(node.path()), nameColumn)
