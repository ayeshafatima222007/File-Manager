# Feature 1 (folder explorer) and Feature 2 (search) on one page.
# It only shows data and calls the functions in features/.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from features.explorer import formatSize
from features.search import searchByPrefix, searchByPrefixAndType, searchByType
from ui.display import dateText, typeText


class ExplorerPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.nodes = []                              # the node of every table row
        self.searchBox = QLineEdit()
        self.searchBox.setPlaceholderText("Search: the start of a name")
        self.typeBox = QLineEdit()
        self.typeBox.setPlaceholderText("Type, like pdf")
        self.typeBox.setMaximumWidth(160)
        self.pathLabel = QLabel("Choose a folder to start.")
        self.pathLabel.setStyleSheet("font-weight: bold")
        self.skippedLabel = QLabel("")
        self.skippedButton = QPushButton("Show")
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Type", "Size", "Modified"])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 420)
        self.table.setColumnWidth(1, 90)
        self.table.setColumnWidth(2, 90)
        self.buildLayout()
        self.searchBox.textChanged.connect(lambda text: self.refresh())
        self.typeBox.textChanged.connect(lambda text: self.refresh())
        self.table.cellDoubleClicked.connect(self.rowOpened)
        self.skippedButton.clicked.connect(self.showSkipped)

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.addWidget(self.pathLabel)
        searchRow = QHBoxLayout()
        searchRow.addWidget(self.searchBox)
        searchRow.addWidget(self.typeBox)
        layout.addLayout(searchRow)
        layout.addWidget(self.table)
        skippedRow = QHBoxLayout()
        skippedRow.addWidget(self.skippedLabel)
        skippedRow.addWidget(self.skippedButton)
        skippedRow.addStretch()
        layout.addLayout(skippedRow)

    # ---------------- showing ----------------
    def searchText(self):
        return self.searchBox.text().strip()

    def typeFilter(self):
        return self.typeBox.text().strip()

    def isSearching(self):
        return self.searchText() != "" or self.typeFilter() != ""

    def refresh(self):
        # Fill everything again from the state. Old nodes are never kept
        state = self.window.state
        explorer = state.explorer
        if explorer.root is None:
            self.pathLabel.setText("Choose a folder to start.")
            self.fillTable([], False)
            self.showSkippedCount(0)
            return
        if self.isSearching():
            nodes = self.findNodes()
            self.pathLabel.setText("Search results: " + str(len(nodes)) + " found")
            self.fillTable(nodes, True)
        else:
            current = explorer.current
            self.pathLabel.setText(current.path() + "   (" + formatSize(current.size) + ")")
            self.fillTable(current.children, False)
        self.showSkippedCount(len(explorer.skipped))

    def findNodes(self):
        state = self.window.state
        text = self.searchText()
        ext = self.typeFilter()
        if text != "" and ext != "":
            return searchByPrefixAndType(state, text, ext)
        if text != "":
            return searchByPrefix(state, text)
        return searchByType(state, ext)

    def fillTable(self, nodes, showPath):
        self.nodes = []
        self.table.setRowCount(len(nodes))
        row = 0
        for node in nodes:
            self.nodes.append(node)
            name = node.path() if showPath else node.name
            values = [name, typeText(node), formatSize(node.size), dateText(node)]
            for column in range(4):
                item = QTableWidgetItem(values[column])
                if column == 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
            row += 1

    def showSkippedCount(self, count):
        self.skippedLabel.setText(str(count) + " item(s) could not be read")
        self.skippedLabel.setVisible(count > 0)
        self.skippedButton.setVisible(count > 0)

    # ---------------- the user acts ----------------
    def selectedNode(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.nodes):
            return None
        return self.nodes[row]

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
