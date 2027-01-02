# Feature 1 (folder explorer) and Feature 2 (search) on one page.
# It only shows data and calls the functions in features/.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QPushButton,
                             QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from algorithms.treeTraversal import collectFiles, countNodes
from features.explorer import formatSize
from features.spaceOverview import filesOfKind
from features.search import searchByPrefix, searchByPrefixAndType, searchByType
from ui.changeFlow import startMove, startNewFolder, startRename
from ui.deleteFlow import startDelete
from ui.display import colorOf, dateText, dotIcon, kindOf
from ui.widgets import SelectionBar, ShareBarDelegate, StatCard, makeCard, shareRole

# table columns
nameColumn, kindColumn, sizeColumn, shareColumn, dateColumn = 0, 1, 2, 3, 4


class ExplorerPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.nodes = []                              # the node of every table row
        self.kind = ""                               # a type like "Videos", chosen on the Overview page
        self.kindFolder = None                       # the folder it was chosen in
        self.pathLabel = QLabel("Choose a folder to start.")
        self.pathLabel.setObjectName("pageTitle")
        self.pathLabel.setWordWrap(True)
        self.sizeCard = StatCard("Size")
        self.filesCard = StatCard("Files")
        self.foldersCard = StatCard("Folders")
        self.searchBox = QLineEdit()
        self.searchBox.setPlaceholderText("Search by the start of a name")
        self.searchBox.setClearButtonEnabled(True)
        self.typeBox = QLineEdit()
        self.typeBox.setPlaceholderText("Type, like pdf")
        self.typeBox.setClearButtonEnabled(True)
        self.typeBox.setMaximumWidth(170)
        self.kindButton = QPushButton("")            # ends the list of one type
        self.kindButton.setObjectName("choice")
        self.kindButton.hide()
        self.skippedLabel = QLabel("")
        self.skippedLabel.setObjectName("muted")
        self.skippedButton = QPushButton("Show")
        self.skippedButton.setObjectName("quiet")
        self.table = QTableWidget(0, 5)
        self.buildTable()
        self.selectionBar = SelectionBar()
        self.extraLayout = QHBoxLayout()             # the row under the table
        self.newFolderButton = self.addQuietButton("New folder", self.newFolderClicked)
        self.renameButton = self.addQuietButton("Rename", self.renameClicked)
        self.moveButton = self.addQuietButton("Move", self.moveClicked)
        self.extraLayout.addWidget(self.selectionBar, 1)
        self.buildLayout()
        self.searchBox.textChanged.connect(lambda text: self.showKind(""))
        self.typeBox.textChanged.connect(lambda text: self.showKind(""))
        self.kindButton.clicked.connect(lambda checked=False: self.showKind(""))
        self.table.itemSelectionChanged.connect(self.showSelection)
        self.selectionBar.button.clicked.connect(self.removeClicked)
        self.table.cellDoubleClicked.connect(self.rowOpened)
        self.skippedButton.clicked.connect(self.showSkipped)

    def addQuietButton(self, text, handler):
        button = QPushButton(text)
        button.setObjectName("quiet")
        button.clicked.connect(lambda checked=False: handler())
        self.extraLayout.addWidget(button)
        return button

    def buildTable(self):
        self.table.setHorizontalHeaderLabels(["NAME", "KIND", "SIZE", "SHARE", "MODIFIED"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(36)
        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(nameColumn, QHeaderView.ResizeMode.Stretch)
        for column, width in [(kindColumn, 100), (sizeColumn, 90), (shareColumn, 110), (dateColumn, 140)]:
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(column, width)
        self.table.setMinimumWidth(570)              # room for every column, also in the smallest window
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table.setItemDelegateForColumn(shareColumn, ShareBarDelegate(self.table, self.window))

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        layout.addWidget(self.pathLabel)
        stats = QHBoxLayout()
        stats.setSpacing(14)
        stats.addWidget(self.sizeCard)
        stats.addWidget(self.filesCard)
        stats.addWidget(self.foldersCard)
        layout.addLayout(stats)
        card = makeCard()
        inside = QVBoxLayout(card)
        inside.setContentsMargins(14, 12, 14, 8)
        searchRow = QHBoxLayout()
        searchRow.addWidget(self.searchBox, 1)
        searchRow.addWidget(self.typeBox)
        searchRow.addWidget(self.kindButton)
        inside.addLayout(searchRow)
        inside.addWidget(self.table)
        inside.addLayout(self.extraLayout)
        skippedRow = QHBoxLayout()
        skippedRow.addWidget(self.skippedLabel)
        skippedRow.addWidget(self.skippedButton)
        skippedRow.addStretch()
        inside.addLayout(skippedRow)
        layout.addWidget(card, 1)

    # ---------------- showing ----------------
    def searchText(self):
        return self.searchBox.text().strip()

    def typeFilter(self):
        return self.typeBox.text().strip()

    def isSearching(self):
        return self.searchText() != "" or self.typeFilter() != ""

    def showKind(self, kind):
        # List all files of one type below the open folder. An empty text ends it
        if kind != "":
            self.leaveLists()
        self.kind = kind
        self.kindFolder = self.window.state.explorer.current
        self.refresh()

    def leaveLists(self):
        # End a search and a list of one type, without filling the table
        self.kind = ""
        for box in [self.searchBox, self.typeBox]:
            box.blockSignals(True)
            box.clear()
            box.blockSignals(False)

    def refresh(self):
        # Fill everything again from the state. Old nodes are never kept
        state = self.window.state
        explorer = state.explorer
        if explorer.root is None:
            self.pathLabel.setText("Choose a folder to start.")
            self.kindButton.hide()
            self.setStats("-", "-", "-")
            self.fillTable([], False, 1)
            self.showSkippedCount(0)
            return
        if self.kindFolder is not explorer.current:
            self.kind = ""                           # another folder is open now
        self.kindButton.setVisible(self.kind != "")
        self.kindButton.setText(self.kind + "  ×")
        self.kindButton.setToolTip("Show the folder again")
        if self.kind != "":
            nodes = filesOfKind(explorer.current, self.kind)
            self.pathLabel.setText(self.kind + " in " + explorer.current.path())
            total = 0
            for node in nodes:
                total += node.size
            self.setStats(formatSize(total), str(len(nodes)), "-")
            self.fillTable(nodes, True, biggestSize(nodes))
        elif self.isSearching():
            nodes = self.findNodes()
            self.pathLabel.setText("Search results")
            self.setStats(str(len(nodes)) + " found", "-", "-")
            self.fillTable(nodes, True, biggestSize(nodes))
        else:
            current = explorer.current
            self.pathLabel.setText(current.path())
            fileCount = len(collectFiles(current))
            folderCount = countNodes(current) - fileCount - 1
            self.setStats(formatSize(current.size), str(fileCount), str(folderCount))
            self.fillTable(current.children, False, current.size)
        self.showSkippedCount(len(explorer.skipped))

    def setStats(self, size, files, folders):
        self.sizeCard.setValue(size)
        self.filesCard.setValue(files)
        self.foldersCard.setValue(folders)

    def findNodes(self):
        state = self.window.state
        text = self.searchText()
        ext = self.typeFilter()
        if text != "" and ext != "":
            return searchByPrefixAndType(state, text, ext)
        if text != "":
            return searchByPrefix(state, text)
        return searchByType(state, ext)

    def fillTable(self, nodes, showPath, total):
        # total is the size that a full bar stands for
        self.table.clearSelection()                  # or another file would be selected in the same row
        self.table.setCurrentCell(-1, -1)
        self.nodes = []
        self.table.setRowCount(len(nodes))
        isDark = self.window.colors.isDark
        row = 0
        for node in nodes:
            self.nodes.append(node)
            kind = kindOf(node)
            name = node.path() if showPath else node.name
            values = [name, kind, formatSize(node.size), "", dateText(node)]
            for column in range(5):
                item = QTableWidgetItem(values[column])
                if column == nameColumn:
                    item.setIcon(dotIcon(colorOf(kind, isDark)))
                    item.setToolTip(node.path())
                elif column == sizeColumn:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                elif column == shareColumn:
                    item.setData(shareRole, node.size / total if total > 0 else 0.0)
                self.table.setItem(row, column, item)
            row += 1
        self.showSelection()

    def showSelection(self):
        node = self.selectedNode()
        self.selectionBar.showNode(node)
        self.renameButton.setEnabled(node is not None)
        self.moveButton.setEnabled(node is not None)
        # in the search results nobody can see in which folder the new one would be
        isOpen = self.window.state.explorer.current is not None
        self.newFolderButton.setEnabled(isOpen and not self.isSearching())

    def showSkippedCount(self, count):
        self.skippedLabel.setText(str(count) + " item(s) could not be read")
        self.skippedLabel.setVisible(count > 0)
        self.skippedButton.setVisible(count > 0)

    # ---------------- the user acts ----------------
    def selectedNode(self):
        # The node of the selected row, or None. The current row alone is not enough: after
        # Ctrl and a click the row is not selected any more, but Qt still calls it current
        row = self.table.currentRow()
        if not self.table.selectedItems() or row < 0 or row >= len(self.nodes):
            return None
        return self.nodes[row]

    def removeClicked(self):
        try:
            startDelete(self.window, self.selectedNode())
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def newFolderClicked(self):
        try:
            startNewFolder(self.window, self.window.state.explorer.current)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def renameClicked(self):
        try:
            startRename(self.window, self.selectedNode())
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def moveClicked(self):
        try:
            startMove(self.window, self.selectedNode())
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def rowOpened(self, row, column):
        try:
            if row < 0 or row >= len(self.nodes):
                return
            self.openNode(self.nodes[row])
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def openNode(self, node):
        explorer = self.window.state.explorer
        if not node.isFolder:
            self.window.openNode(node)               # also refreshes the recent panel
            return
        if node.parent is explorer.current and explorer.openFolder(node.name):
            self.searchBox.clear()                   # clearing refreshes by itself
            self.typeBox.clear()
            self.window.refresh()
        else:
            self.window.statusBar().showMessage("Clear the search to open a folder from another place.", 5000)

    def showSkipped(self):
        try:
            lines = []
            for path, reason in self.window.state.explorer.skipped:
                lines.append(path + "   " + reason)
            self.window.showLines("Items that could not be read", lines)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))


def biggestSize(nodes):
    # The size that fills a bar when nothing else is known: the biggest result
    biggest = 0
    for node in nodes:
        if node.size > biggest:
            biggest = node.size
    return biggest
