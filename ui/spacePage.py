# Feature 3: biggest files and duplicate files.
# Both lists keep the tree node of every row. The bar in extraLayout removes the selected file.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSpinBox,
                             QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem,
                             QVBoxLayout, QWidget)

from features.explorer import formatSize, isInside
from features.spaceDuplicates import (DuplicateGroup, findDuplicates, findLargestFiles,
                                      showRecoverableSpace)
from ui.deleteFlow import startDelete
from ui.display import colorOf, dateText, dotIcon, kindOf
from ui.widgets import SelectionBar, ShareBarDelegate, makeCard, shareRole

nodeRole = Qt.ItemDataRole.UserRole


class SpacePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.groups = []                             # DuplicateGroup list from the last search
        self.groupsRoot = None                       # the tree those groups were found in
        self.searched = False                        # True after Find duplicates ran on that tree
        self.biggest = []                            # nodes of the rows in the biggest table
        self.countBox = QSpinBox()
        self.countBox.setRange(1, 1000)
        self.countBox.setValue(10)
        self.biggestTable = QTableWidget(0, 4)
        self.buildBiggestTable()
        self.freeValue = QLabel("-")                 # the big number in the lime box
        self.freeValue.setObjectName("bigValue")
        self.findButton = QPushButton("Find duplicates")
        self.totalLabel = QLabel("Press the button to look for duplicate files.")
        self.dupTree = QTreeWidget()
        self.dupTree.setHeaderLabels(["DUPLICATE FILES", "SIZE", "MODIFIED"])
        dupHeader = self.dupTree.header()
        dupHeader.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        dupHeader.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        dupHeader.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.dupTree.setColumnWidth(1, 120)
        self.dupTree.setColumnWidth(2, 140)
        self.dupTree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.extraLayout = QHBoxLayout()             # the row under the lists, for more buttons later
        self.selectionBar = SelectionBar()
        self.extraLayout.addWidget(self.selectionBar, 1)
        self.buildLayout()
        self.countBox.valueChanged.connect(lambda value: self.fillBiggest())
        self.findButton.clicked.connect(self.findClicked)
        self.biggestTable.itemSelectionChanged.connect(self.biggestSelected)
        self.dupTree.itemSelectionChanged.connect(self.duplicateSelected)
        self.selectionBar.button.clicked.connect(self.removeClicked)

    def buildBiggestTable(self):
        table = self.biggestTable
        table.setHorizontalHeaderLabels(["PATH", "SIZE", "SHARE", "MODIFIED"])
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setShowGrid(False)
        table.setWordWrap(False)
        table.verticalHeader().hide()
        table.verticalHeader().setDefaultSectionSize(34)
        header = table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in [(1, 90), (2, 110), (3, 140)]:
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Fixed)
            table.setColumnWidth(column, width)
        table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        table.setItemDelegateForColumn(2, ShareBarDelegate(table, self.window))

    def buildLayout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        title = QLabel("Space and duplicates")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        callout = makeCard("callout")                # the lime "can be freed" box
        box = QHBoxLayout(callout)
        box.setContentsMargins(20, 14, 20, 14)
        words = QVBoxLayout()
        small = QLabel("CAN BE FREED")
        small.setStyleSheet("font-size: 11px; font-weight: 700; letter-spacing: 1px;")
        words.addWidget(small)
        words.addWidget(self.freeValue)
        words.addWidget(self.totalLabel)
        box.addLayout(words, 1)
        box.addWidget(self.findButton)
        layout.addWidget(callout)

        biggestCard = makeCard()
        inside = QVBoxLayout(biggestCard)
        inside.setContentsMargins(14, 12, 14, 8)
        top = QHBoxLayout()
        label = QLabel("BIGGEST FILES")
        label.setObjectName("cardTitle")
        top.addWidget(label)
        top.addStretch()
        top.addWidget(QLabel("Show"))
        top.addWidget(self.countBox)
        inside.addLayout(top)
        inside.addWidget(self.biggestTable)
        layout.addWidget(biggestCard, 1)

        dupCard = makeCard()
        dupInside = QVBoxLayout(dupCard)
        dupInside.setContentsMargins(14, 12, 14, 8)
        dupInside.addWidget(self.dupTree)
        dupInside.addLayout(self.extraLayout)
        layout.addWidget(dupCard, 1)

    # ---------------- showing ----------------
    def refresh(self):
        # Fill both lists again. Duplicates found in an old scan are dropped,
        # and files that have left the tree are taken out of the groups
        root = self.window.state.explorer.root
        if root is not self.groupsRoot:
            self.groups = []
            self.groupsRoot = root
            self.searched = False                    # a new scan: nothing searched yet
        else:
            self.dropGoneFiles(root)
        self.fillBiggest()
        self.fillDuplicates()
        self.showSelection()                         # filling the tree again sends no signal

    def dropGoneFiles(self, root):
        kept = []
        for group in self.groups:
            files = []
            for node in group.files:
                if isInside(node, root):
                    files.append(node)
            if len(files) >= 2:
                kept.append(DuplicateGroup(group.size, files))
        self.groups = kept

    def forgetDuplicates(self):
        # After an undo a copy can be back, and the old search does not know it
        self.groups = []
        self.searched = False

    def fillBiggest(self):
        self.biggestTable.clearSelection()           # or another file would be selected in the same row
        self.biggestTable.setCurrentCell(-1, -1)
        self.biggest = findLargestFiles(self.window.state, self.countBox.value())
        self.biggestTable.setRowCount(len(self.biggest))
        isDark = self.window.colors.isDark
        top = self.biggest[0].size if len(self.biggest) > 0 else 0
        row = 0
        for node in self.biggest:
            values = [node.path(), formatSize(node.size), "", dateText(node)]
            for column in range(4):
                item = QTableWidgetItem(values[column])
                if column == 0:
                    item.setIcon(dotIcon(colorOf(kindOf(node), isDark)))
                elif column == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                elif column == 2:
                    item.setData(shareRole, node.size / top if top > 0 else 0.0)
                self.biggestTable.setItem(row, column, item)
            row += 1

    def fillDuplicates(self):
        self.dupTree.clear()
        isDark = self.window.colors.isDark
        for group in self.groups:
            text = str(len(group.files)) + " copies of " + formatSize(group.size)
            head = QTreeWidgetItem([text, "waste " + formatSize(group.wastedSpace()), ""])
            self.dupTree.addTopLevelItem(head)
            for node in group.files:
                child = QTreeWidgetItem([node.path(), formatSize(node.size), dateText(node)])
                child.setIcon(0, dotIcon(colorOf(kindOf(node), isDark)))
                child.setData(0, nodeRole, node)
                head.addChild(child)
            head.setExpanded(True)
        if self.window.state.explorer.root is None:
            self.totalLabel.setText("Choose a folder first.")
            self.freeValue.setText("-")
        elif self.searched:
            self.totalLabel.setText(self.totalText())
            self.freeValue.setText(formatSize(showRecoverableSpace(self.groups)))
        else:
            self.totalLabel.setText("Press the button to look for duplicate files.")
            self.freeValue.setText("-")

    def showSelection(self):
        self.selectionBar.showNode(self.selectedNode())

    def totalText(self):
        if len(self.groups) == 0:
            return "No duplicate files found."
        return "You can recover " + formatSize(showRecoverableSpace(self.groups))

    # ---------------- the user acts ----------------
    def biggestSelected(self):
        # Only one of the two lists has a selection, also with the arrow keys
        if self.biggestTable.selectedItems():
            self.dupTree.clearSelection()
        self.showSelection()

    def duplicateSelected(self):
        if self.dupTree.selectedItems():
            self.biggestTable.clearSelection()
        self.showSelection()

    def removeClicked(self):
        try:
            startDelete(self.window, self.selectedNode())
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def findClicked(self):
        try:
            if self.window.state.explorer.root is None:
                self.window.showError("Choose a folder first.")
                return
            state = self.window.state
            self.window.runInBackground("Looking for duplicate files ...",
                                        lambda: findDuplicates(state), self.duplicatesFound)
        except (OSError, ValueError) as error:
            self.window.showError(str(error))

    def duplicatesFound(self, result):
        groups, unreadable = result
        self.groups = groups
        self.groupsRoot = self.window.state.explorer.root
        self.searched = True
        self.refresh()
        self.window.overviewPage.showFree()
        if len(unreadable) > 0:
            self.window.showLines("Files that could not be read", unreadable)

    def selectedNode(self):
        # The node of the selected row in either list, or None
        row = self.biggestTable.currentRow()
        if self.biggestTable.selectedItems() and 0 <= row < len(self.biggest):
            return self.biggest[row]
        items = self.dupTree.selectedItems()
        if items:
            return items[0].data(0, nodeRole)
        return None
