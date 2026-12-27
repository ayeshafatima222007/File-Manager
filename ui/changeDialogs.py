# The two dialogs for changing files: one asks for a name, one for a folder.
# MainWindow.askName and MainWindow.askFolder open them.

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTreeWidget,
                             QTreeWidgetItem, QVBoxLayout)

from algorithms.fileNames import extensionOf, nameProblem
from features.explorer import isInside
from features.fileActions import lastName
from ui.display import colorOf, dotIcon, folderKind
from ui.widgets import ShortLabel

folderRole = Qt.ItemDataRole.UserRole                # the tree node of a row


def makeButtons(dialog, yesText):
    # Cancel and the yes button at the bottom right. Returns the row and the yes button
    cancelButton = QPushButton("Cancel")
    cancelButton.setObjectName("quiet")
    cancelButton.setAutoDefault(False)
    cancelButton.clicked.connect(dialog.reject)
    yesButton = QPushButton(yesText)
    yesButton.setDefault(True)                       # Enter presses it, but not while it is disabled
    yesButton.setEnabled(False)
    yesButton.clicked.connect(dialog.accept)
    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(cancelButton)
    row.addWidget(yesButton)
    return row, yesButton


class NameDialog(QDialog):
    # For Rename and for New folder. oldName is empty for a new folder
    def __init__(self, parent, title, oldName, isFolder, yesText):
        super().__init__(parent)
        self.setObjectName("confirm")
        self.setWindowTitle(title)
        self.oldName = oldName
        titleLabel = ShortLabel(title)
        titleLabel.setObjectName("pageTitle")
        self.field = QLineEdit(oldName)
        self.field.setMinimumWidth(420)
        self.problemLabel = QLabel("")               # why the name is not allowed
        self.problemLabel.setObjectName("problem")
        buttons, self.yesButton = makeButtons(self, yesText)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(titleLabel)
        layout.addWidget(self.field)
        layout.addWidget(self.problemLabel)
        layout.addLayout(buttons)
        self.selectName(isFolder)
        self.field.setFocus()
        self.field.textChanged.connect(lambda text: self.check())

    def selectName(self, isFolder):
        # Select what the user wants to change: for a file the part before the extension
        self.field.selectAll()
        if not isFolder:
            self.field.end(False)
            self.field.cursorBackward(False, len(extensionOf(self.oldName)))
            self.field.setSelection(0, self.field.cursorPosition())

    def name(self):
        return self.field.text()

    def check(self):
        # Runs after every key. The yes button works only with a good name
        problem = nameProblem(self.name())
        if problem == "" and self.name() == self.oldName:
            problem = "this is already the name"
        self.problemLabel.setText(problem)
        self.yesButton.setEnabled(problem == "")


class FolderDialog(QDialog):
    # For Move. Shows all folders of the scanned folder. They come from our tree, not from the disk
    def __init__(self, parent, title, node, root, colors):
        super().__init__(parent)
        self.setObjectName("confirm")
        self.setWindowTitle(title)
        self.resize(520, 440)
        self.node = node                             # what will be moved
        self.mutedColor = QColor(colors.textMuted)
        self.icon = dotIcon(colorOf(folderKind, colors.isDark))
        titleLabel = ShortLabel(title)
        titleLabel.setObjectName("pageTitle")
        hint = QLabel("Choose the new folder. If the name is taken there, it gets a number.")
        hint.setObjectName("muted")
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        buttons, self.yesButton = makeButtons(self, "Move here")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(titleLabel)
        layout.addWidget(hint)
        layout.addWidget(self.tree, 1)
        layout.addLayout(buttons)
        self.addFolder(root, self.tree.invisibleRootItem())
        self.tree.itemSelectionChanged.connect(
            lambda: self.yesButton.setEnabled(self.selectedFolder() is not None))

    def addFolder(self, folder, parentItem):
        # One row for folder and, below it, one for each folder inside it. O(n) rows
        name = lastName(folder.name)                 # the name of the root is a full path
        if name == "":
            name = folder.name                       # a drive, "C:/"
        item = QTreeWidgetItem([name])
        item.setIcon(0, self.icon)
        item.setToolTip(0, folder.path())
        item.setData(0, folderRole, folder)
        parentItem.addChild(item)
        isMoved = isInside(folder, self.node)        # the item itself, or something inside it
        if isMoved or folder is self.node.parent:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            item.setForeground(0, self.mutedColor)
        if folder is self.node.parent:
            item.setText(0, name + "   (it is here now)")
        for child in folder.children:
            if child.isFolder:
                self.addFolder(child, item)
        # open the way down to where the item is now, so the user sees the place
        item.setExpanded(isInside(self.node, folder) and not isMoved)

    def selectedFolder(self):
        items = self.tree.selectedItems()
        if len(items) == 0:
            return None
        return items[0].data(0, folderRole)
