# Feature 5: the bin and the history on one page.
# It only shows data and calls the functions in features/.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QPushButton,
                             QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from features.explorer import formatSize
from features.fileActions import canUndo, viewHistory
from features.safeDelete import emptyBin, getBinItems, restoreFile
from ui.display import colorOf, dotIcon, kindOf, placeText, timeText
from ui.widgets import StatCard, makeCard


class BinPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.items = []                              # the BinItem of every row in the bin table
        self.countCard = StatCard("Items in the bin")
        self.sizeCard = StatCard("Freed by emptying")
        self.binTable = makeTable(["NAME", "KIND", "ORIGINAL FOLDER", "SIZE", "DELETED"],
                                  [(1, 90), (3, 80), (4, 130)])
        self.binTable.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.restoreButton = QPushButton("Restore")
        self.emptyButton = QPushButton("Empty bin")
        self.emptyButton.setObjectName("dangerQuiet")
        self.historyTable = makeTable(["WHAT WAS DONE", "ACTIONS", "WHEN", "UNDO"],
                                      [(1, 80), (2, 130), (3, 90)])
        # no row can be chosen here: the history is a stack, so only the top one can be undone
        self.historyTable.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.historyTable.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.undoButton = QPushButton("Undo last action")
        self.undoButton.setObjectName("quiet")
        self.buildLayout()
        self.binTable.itemSelectionChanged.connect(self.showSelection)
        self.restoreButton.clicked.connect(self.restoreClicked)
        self.emptyButton.clicked.connect(self.emptyClicked)
        self.undoButton.clicked.connect(self.undoClicked)

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        title = QLabel("Bin and history")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        stats = QHBoxLayout()
        stats.setSpacing(14)
        stats.addWidget(self.countCard)
        stats.addWidget(self.sizeCard)
        layout.addLayout(stats)
        layout.addWidget(makeTableCard("THE BIN", "Restore puts any item back in its old folder.",
                                       self.binTable, [self.restoreButton, self.emptyButton]), 1)
        layout.addWidget(makeTableCard("HISTORY", "Undo takes back the newest entry, then the one below it.",
                                       self.historyTable, [self.undoButton]), 1)

    # ---------------- showing ----------------
    def refresh(self):
        # Fill everything again from the state. Before startUp the bin and the history are not
        # loaded. Asking for them here would load them, and their messages would be lost
        state = self.window.state
        items = getBinItems(state) if state.bin.loaded else []
        self.fillBin(items)
        if state.bin.loaded:
            self.countCard.setValue(str(state.bin.size) + " of " + str(state.bin.limit))
            self.sizeCard.setValue(formatSize(state.bin.totalSize))
        else:
            self.countCard.setValue("-")
            self.sizeCard.setValue("-")
        self.emptyButton.setEnabled(len(items) > 0)
        self.fillHistory(viewHistory(state) if state.history.loaded else [])
        self.undoButton.setEnabled(state.history.loaded and canUndo(state))

    def fillBin(self, items):
        # items are newest first
        self.binTable.clearSelection()               # or another item would be selected in the same row
        self.binTable.setCurrentCell(-1, -1)
        self.items = items
        self.binTable.setRowCount(len(items))
        isDark = self.window.colors.isDark
        for row in range(len(items)):
            item = items[row]
            kind = kindOf(item)                      # "Folder" marks a folder
            values = [item.name, kind, placeText(item), formatSize(item.size), timeText(item.deletedAt)]
            fillRow(self.binTable, row, values, 3)
            self.binTable.item(row, 0).setIcon(dotIcon(colorOf(kind, isDark)))
        self.showSelection()

    def fillHistory(self, groups):
        # groups are newest first, so row 0 is the top of the stack
        self.historyTable.clearSelection()
        self.historyTable.setCurrentCell(-1, -1)
        self.historyTable.setRowCount(len(groups))
        for row in range(len(groups)):
            group = groups[row]
            mark = "Next" if row == 0 else ""
            fillRow(self.historyTable, row,
                    [group.label, str(len(group.actions)), timeText(group.time), mark], 1)

    def showSelection(self):
        self.restoreButton.setEnabled(self.selectedItem() is not None)

    # ---------------- the user acts ----------------
    def selectedItem(self):
        # The BinItem of the selected row, or None
        row = self.binTable.currentRow()
        if not self.binTable.selectedItems() or row < 0 or row >= len(self.items):
            return None
        return self.items[row]

    def restoreClicked(self):
        try:
            item = self.selectedItem()
            if item is None:
                self.window.showError("Select an item in the bin first.")
                return
            state = self.window.state
            binId = item.binId
            oldPath = item.originalPath
            self.window.runInBackground("Restoring " + item.name + " ...", lambda: restoreFile(state, binId),
                                        lambda path: self.restored(path, oldPath))
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def restored(self, path, oldPath):
        self.window.spacePage.forgetDuplicates()     # a copy can be back
        self.window.refresh()
        text = "Restored: " + path
        if path != oldPath:
            text += "   (the old name was taken)"
        self.window.statusBar().showMessage(text, 10000)

    def emptyClicked(self):
        try:
            if len(self.items) == 0:
                return
            state = self.window.state
            rows = []
            for item in self.items:
                rows.append((item.name, placeText(item), formatSize(item.size)))
            message = "Everything in the bin is deleted forever, and Undo cannot bring it back. This frees " \
                      + formatSize(state.bin.totalSize) + "."
            if self.window.askUser("Empty the bin", message, rows, [], "Delete forever"):
                self.window.runInBackground("Emptying the bin ...", lambda: emptyBin(state), self.emptied)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def emptied(self, result):
        freedBytes, problems = result
        self.window.refresh()
        self.window.statusBar().showMessage("Freed " + formatSize(freedBytes) + ".", 5000)
        if len(problems) > 0:
            lines = []
            for path, reason in problems:
                lines.append(path + "   " + reason)
            self.window.showLines("Items that could not be deleted", lines)

    def undoClicked(self):
        try:
            self.window.undoLast()                   # the same as the button in the toolbar
        except (OSError, ValueError) as error:
            self.window.showError(str(error))


# ---------------- building ----------------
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
