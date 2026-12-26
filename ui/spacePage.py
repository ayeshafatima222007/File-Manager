# Feature 3: biggest files and duplicate files.
# Both lists keep the tree node of every row. Uswa adds a Remove button in extraLayout.

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHBoxLayout, QLabel, QPushButton, QSpinBox,
                             QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem,
                             QVBoxLayout, QWidget)

from features.explorer import formatSize, isInside
from features.spaceDuplicates import (DuplicateGroup, findDuplicates, findLargestFiles,
                                      showRecoverableSpace)
from ui.display import dateText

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
        self.biggestTable = QTableWidget(0, 3)
        self.biggestTable.setHorizontalHeaderLabels(["Path", "Size", "Modified"])
        self.biggestTable.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.biggestTable.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.biggestTable.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.biggestTable.verticalHeader().hide()
        self.biggestTable.horizontalHeader().setStretchLastSection(True)
        self.biggestTable.setColumnWidth(0, 480)
        self.biggestTable.setColumnWidth(1, 90)
        self.findButton = QPushButton("Find duplicates")
        self.totalLabel = QLabel("Press the button to look for duplicate files.")
        self.dupTree = QTreeWidget()
        self.dupTree.setHeaderLabels(["Duplicate files", "Size", "Modified"])
        self.dupTree.setColumnWidth(0, 480)
        self.dupTree.setColumnWidth(1, 90)
        self.extraLayout = QHBoxLayout()             # free space for buttons under the tables
        self.buildLayout()
        self.countBox.valueChanged.connect(lambda value: self.fillBiggest())
        self.findButton.clicked.connect(self.findClicked)
        self.biggestTable.cellClicked.connect(lambda row, column: self.dupTree.clearSelection())
        self.dupTree.itemClicked.connect(lambda item, column: self.biggestTable.clearSelection())

    def buildLayout(self):
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Biggest files:"))
        top.addWidget(self.countBox)
        top.addStretch()
        layout.addLayout(top)
        layout.addWidget(self.biggestTable)
        middle = QHBoxLayout()
        middle.addWidget(self.findButton)
        middle.addWidget(self.totalLabel)
        middle.addStretch()
        layout.addLayout(middle)
        layout.addWidget(self.dupTree)
        layout.addLayout(self.extraLayout)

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

    def fillBiggest(self):
        self.biggest = findLargestFiles(self.window.state, self.countBox.value())
        self.biggestTable.setRowCount(len(self.biggest))
        row = 0
        for node in self.biggest:
            values = [node.path(), formatSize(node.size), dateText(node)]
            for column in range(3):
                item = QTableWidgetItem(values[column])
                if column == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.biggestTable.setItem(row, column, item)
            row += 1

    def fillDuplicates(self):
        self.dupTree.clear()
        for group in self.groups:
            text = str(len(group.files)) + " copies of " + formatSize(group.size)
            head = QTreeWidgetItem([text, "waste " + formatSize(group.wastedSpace()), ""])
            self.dupTree.addTopLevelItem(head)
            for node in group.files:
                child = QTreeWidgetItem([node.path(), formatSize(node.size), dateText(node)])
                child.setData(0, nodeRole, node)
                head.addChild(child)
            head.setExpanded(True)
        if self.window.state.explorer.root is None:
            self.totalLabel.setText("Choose a folder first.")
        elif self.searched:
            self.totalLabel.setText(self.totalText())
        else:
            self.totalLabel.setText("Press the button to look for duplicate files.")

    def totalText(self):
        if len(self.groups) == 0:
            return "No duplicate files found."
        return "You can recover " + formatSize(showRecoverableSpace(self.groups))

    # ---------------- the user acts ----------------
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
