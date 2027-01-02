# The main window. It is thin: it shows data and calls the functions in features/.
# Slow work runs in a worker thread (runInBackground), one job at a time, because
# AppState has no lock. Pages for later features are added with addPage.

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QListWidget,
                             QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit,
                             QProgressBar, QPushButton, QSizePolicy, QStackedWidget, QToolBar,
                             QVBoxLayout, QWidget)

from core.hashMap import HashMap
from features.fileActions import canUndo, loadHistory, undo, viewHistory
from features.explorer import formatSize
from features.recentFiles import getRecentFiles, openFile
from features.safeDelete import loadBin
from services import fileSystem
from services.appState import AppState
from services.storage import loadData, saveData
from algorithms.treeTraversal import collectFiles
from ui.advisorPage import AdvisorPage
from ui.binPage import BinPage
from ui.changeDialogs import FolderDialog, NameDialog
from ui.confirmDialog import ConfirmDialog
from ui.display import colorOf, dotIcon, kindOf
from ui.explorerPage import ExplorerPage
from ui.linksPage import LinksPage
from ui.organizePage import OrganizePage
from ui.overviewPage import OverviewPage
from ui.sidePanel import FolderTree, PageStrip, logoPixmap
from ui.sortPage import SortPage
from ui.spacePage import SpacePage
from ui.theme import Colors, styleSheet
from ui.widgets import ShortLabel, makeCard

settingsFile = "settings.json"


def systemIsDark():
    # True if the computer is set to a dark theme
    app = QApplication.instance()
    if app is None:
        return False
    return app.styleHints().colorScheme() == Qt.ColorScheme.Dark


class Job(QThread):
    # Runs work() outside the main thread. work must never touch a widget.
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, work):
        super().__init__()
        self.work = work

    def run(self):
        try:
            result = self.work()
        except Exception as error:
            self.failed.emit(describeError(error))
            return
        self.succeeded.emit(result)


def describeError(error):
    text = str(error)
    if text == "":
        text = type(error).__name__
    return text


class MainWindow(QMainWindow):
    def __init__(self, state=None):
        super().__init__()
        self.state = state if state is not None else AppState()    # the one shared state
        self.pages = []
        self.job = None
        self.whenDone = None
        self.setWindowTitle("Smart File Manager")
        self.resize(1200, 720)
        self.colors = Colors(systemIsDark())
        self.setStyleSheet(styleSheet(self.colors))
        self.buildToolbar()
        self.buildCentre()
        self.buildStatusBar()
        self.explorerPage = ExplorerPage(self)
        self.spacePage = SpacePage(self)
        self.overviewPage = OverviewPage(self)
        self.addPage("Overview", self.overviewPage)
        self.addPage("Explorer", self.explorerPage)
        self.addPage("Space and duplicates", self.spacePage)
        self.advisorPage = AdvisorPage(self)
        self.addPage("Cleanup Advisor", self.advisorPage)
        self.linksPage = LinksPage(self)
        self.addPage("Links", self.linksPage)
        self.organizePage = OrganizePage(self)
        self.addPage("Organize", self.organizePage)
        self.sortPage = SortPage(self)
        self.addPage("Sort comparison", self.sortPage)
        self.binPage = BinPage(self)
        self.addPage("Bin and history", self.binPage)
        self.refresh()

    # ---------------- building ----------------
    def buildToolbar(self):
        self.toolbar = QToolBar("Main")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)
        self.logo = QLabel()
        self.toolbar.addWidget(self.logo)
        brand = QLabel("Smart File Manager")
        brand.setObjectName("brand")
        self.toolbar.addWidget(brand)
        self.backAction = self.addButton("Back", self.goBack)
        self.forwardAction = self.addButton("Forward", self.goForward)
        self.undoAction = self.addButton("Undo", self.undoLast)
        space = QWidget()                            # takes all free room, so the next button is at the right end
        space.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.toolbar.addWidget(space)
        self.themeAction = self.addButton("", self.switchTheme)
        self.showThemeText()

    def addButton(self, text, handler):
        action = QAction(text, self)
        action.triggered.connect(lambda checked=False: handler())
        self.toolbar.addAction(action)
        return action

    def buildCentre(self):
        # left: a strip with a picture for each page, and the panel with the folders.
        # right: the tabs, and the page below them
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setFlow(QListWidget.Flow.LeftToRight)
        self.nav.setWrapping(False)
        self.nav.setFixedHeight(37)
        self.stack = QStackedWidget()
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.rail = PageStrip(self)
        self.nav.currentRowChanged.connect(self.rail.showPage)
        self.buildSidebar()
        centre = QWidget()
        row = QHBoxLayout(centre)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.rail)
        row.addWidget(self.sidebar)
        right = QVBoxLayout()
        right.setSpacing(0)
        right.addWidget(self.nav)
        body = QWidget()
        bodyRow = QHBoxLayout(body)
        bodyRow.setContentsMargins(14, 10, 14, 10)
        bodyRow.addWidget(self.stack, 1)
        right.addWidget(body, 1)
        row.addLayout(right, 1)
        self.setCentralWidget(centre)

    def buildSidebar(self):
        self.sidebar = QWidget()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(248)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(0, 0, 0, 6)
        side.setSpacing(0)

        side.addWidget(self.makeSideTitle("ANALYSIS"))
        box = QVBoxLayout()
        box.setContentsMargins(12, 10, 12, 12)
        box.setSpacing(8)
        card = makeCard("folderCard")
        inside = QVBoxLayout(card)
        inside.setContentsMargins(12, 8, 12, 8)
        inside.setSpacing(1)
        self.folderName = ShortLabel()
        self.folderName.setObjectName("rowName")
        self.folderPath = ShortLabel()
        self.folderPath.setObjectName("smallMuted")
        inside.addWidget(self.folderName)
        inside.addWidget(self.folderPath)
        box.addWidget(card)
        buttons = QHBoxLayout()
        buttons.setSpacing(6)
        self.rescanAction = QAction("Rescan", self)
        self.rescanAction.triggered.connect(lambda checked=False: self.rescan())
        self.chooseAction = QAction("Choose folder", self)
        self.chooseAction.setShortcut("Ctrl+O")
        self.addAction(self.chooseAction)            # the shortcut works in the whole window
        self.chooseAction.triggered.connect(lambda checked=False: self.chooseFolder())
        self.rescanButton = self.addSideButton(buttons, self.rescanAction)
        self.chooseButton = self.addSideButton(buttons, self.chooseAction)
        box.addLayout(buttons)
        side.addLayout(box)

        side.addWidget(self.makeSideTitle("FOLDERS"))
        self.folderTree = FolderTree(self)
        side.addWidget(self.folderTree, 3)

        self.recentPanel = QWidget()
        recent = QVBoxLayout(self.recentPanel)
        recent.setContentsMargins(0, 0, 0, 0)
        recent.setSpacing(0)
        title = self.makeSideTitle("RECENT FILES")
        title.setToolTip("Double-click to open again")
        recent.addWidget(title)
        self.recentList = QListWidget()
        self.recentList.setObjectName("recent")
        self.recentList.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.recentList.itemDoubleClicked.connect(self.recentClicked)
        self.recentList.setMinimumHeight(60)
        recent.addWidget(self.recentList)
        side.addWidget(self.recentPanel, 2)

    def makeSideTitle(self, text):
        label = QLabel(text)
        label.setObjectName("sideTitle")
        return label

    def addSideButton(self, layout, action):
        # A normal button that does what the action does, and is disabled together with it
        button = QPushButton(action.text())
        button.clicked.connect(lambda checked=False: action.trigger())
        action.changed.connect(lambda: button.setEnabled(action.isEnabled()))
        layout.addWidget(button, 1)
        return button

    def buildStatusBar(self):
        self.busyLabel = QLabel("")
        self.busyBar = QProgressBar()
        self.busyBar.setRange(0, 0)                  # a moving bar, no percentage
        self.busyBar.setMaximumWidth(160)
        self.busyLabel.hide()
        self.busyBar.hide()
        self.statusBar().addWidget(self.busyLabel)
        self.statusBar().addWidget(self.busyBar)
        self.summary = QLabel("")
        self.statusBar().addPermanentWidget(self.summary)
        # a long path can be cut off there, so the tooltip has all of it
        self.statusBar().messageChanged.connect(self.statusBar().setToolTip)

    # ---------------- the interface for pages ----------------
    def addPage(self, title, page):
        self.stack.addWidget(page)
        self.nav.addItem(title)
        self.rail.addPage(title)
        self.pages.append(page)
        if self.nav.currentRow() < 0:
            self.nav.setCurrentRow(0)
        self.fitTabs()

    def fitTabs(self):
        # The window is never narrower than all tabs together
        width = 0
        for row in range(self.nav.count()):
            width += self.nav.sizeHintForIndex(self.nav.indexFromItem(self.nav.item(row))).width()
        self.nav.setMinimumWidth(width + 2)

    def showEvent(self, event):
        super().showEvent(event)
        self.fitTabs()                               # the style sheet gives the tabs their size only now

    def showPage(self, page):
        self.nav.setCurrentRow(self.stack.indexOf(page))

    def goToFolder(self, folder):
        # Open a folder from the tree at the left or from the blocks of the Overview
        if self.isBusy():
            return
        self.state.explorer.goTo(folder)
        if self.stack.currentWidget() not in [self.overviewPage, self.explorerPage, self.organizePage]:
            self.showPage(self.explorerPage)         # the other pages do not show the open folder
        self.explorerPage.leaveLists()
        self.refresh()

    def refresh(self):
        # Call after anything changed. Every table is filled again from the state,
        # because the nodes of an old scan are not valid after a new scan.
        explorer = self.state.explorer
        self.backAction.setEnabled(explorer.canGoBack())
        self.forwardAction.setEnabled(explorer.canGoForward())
        self.rescanAction.setEnabled(explorer.root is not None)
        self.showUndo()
        self.fillRecent()
        self.showSide()
        for page in self.pages:
            if hasattr(page, "refresh"):
                page.refresh()
        self.overviewPage.showFree()                 # again: only now the duplicates are up to date

    def showSide(self):
        root = self.state.explorer.root
        self.logo.setPixmap(logoPixmap(self.colors))
        self.rail.refresh()
        self.folderTree.refresh()
        # the strong button is the one to press first
        self.chooseButton.setObjectName("" if root is None else "quiet")
        self.rescanButton.setObjectName("quiet" if root is None else "")
        for button in [self.chooseButton, self.rescanButton]:
            button.style().unpolish(button)
            button.style().polish(button)
        if root is None:
            self.folderName.showText("No folder yet")
            self.folderPath.showText("Choose a folder to start")
            self.summary.setText("")
            return
        path = root.path()
        self.folderName.showText(path.rstrip("/").split("/")[-1])
        self.folderPath.showText(path)
        self.summary.setText(formatSize(root.size) + " in " + str(len(collectFiles(root))) + " files")

    def showUndo(self):
        # Before startUp the history is not loaded. canUndo would load it here, and its
        # messages for the user would be lost
        possible = self.state.history.loaded and canUndo(self.state)
        self.undoAction.setEnabled(possible)
        if possible:
            self.undoAction.setToolTip("Undo: " + viewHistory(self.state)[0].label)
        else:
            self.undoAction.setToolTip("Nothing to undo")

    def selectedNode(self):
        return self.explorerPage.selectedNode()

    def isBusy(self):
        return self.job is not None

    def runInBackground(self, text, work, whenDone):
        # Run work() in a worker thread, then call whenDone(result) in the main thread.
        # One job at a time. Returns False if a job is already running.
        if self.job is not None:
            return False
        self.whenDone = whenDone
        self.job = Job(work)
        self.job.succeeded.connect(self.jobSucceeded)
        self.job.failed.connect(self.jobFailed)
        self.setBusy(True, text)
        self.job.start()
        return True

    def showError(self, text):
        QMessageBox.critical(self, "Problem", text)

    def askUser(self, title, message, items, warnings, yesText, isDanger=True):
        # True only if the user pressed the yes button. isDanger makes that button red.
        # See ui/confirmDialog.py
        dialog = ConfirmDialog(self, title, message, items, warnings, yesText, isDanger)
        return dialog.exec() == QDialog.DialogCode.Accepted

    def showLines(self, title, lines):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.resize(620, 400)
        layout = QVBoxLayout(dialog)
        box = QPlainTextEdit()
        box.setReadOnly(True)
        box.setPlainText("\n".join(lines))
        layout.addWidget(box)
        ok = QPushButton("OK")
        ok.clicked.connect(dialog.accept)
        layout.addWidget(ok)
        dialog.exec()

    def askName(self, title, oldName, isFolder, yesText):
        # The new name, or None after Cancel. oldName is empty for a new folder
        dialog = NameDialog(self, title, oldName, isFolder, yesText)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.name()
        return None

    def askFolder(self, title, node):
        # The folder that node should move to, as a tree node, or None after Cancel
        dialog = FolderDialog(self, title, node, self.state.explorer.root, self.colors)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.selectedFolder()
        return None

    # ---------------- the worker thread ----------------
    def setBusy(self, busy, text=""):
        self.toolbar.setEnabled(not busy)
        self.nav.setEnabled(not busy)
        self.rail.setEnabled(not busy)
        self.sidebar.setEnabled(not busy)
        self.stack.setEnabled(not busy)
        self.recentPanel.setEnabled(not busy)
        self.busyLabel.setText(text)
        self.busyLabel.setVisible(busy)
        self.busyBar.setVisible(busy)

    def endJob(self):
        job = self.job
        job.wait()                                   # it has already emitted its last signal
        self.job = None
        self.setBusy(False)

    def jobSucceeded(self, result):
        self.endJob()
        whenDone = self.whenDone
        self.whenDone = None
        try:
            whenDone(result)
        except Exception as error:                   # an error in a slot would close the app
            self.showError(describeError(error))

    def jobFailed(self, text):
        self.endJob()
        self.whenDone = None
        self.refresh()                               # the job may have changed some files before it failed
        self.showError(text)

    def closeEvent(self, event):
        if self.job is not None:
            self.job.wait()                          # do not stop in the middle of a job
        event.accept()

    # ---------------- the toolbar ----------------
    def chooseFolder(self):
        path = QFileDialog.getExistingDirectory(self, "Choose a folder to manage")
        if path != "":
            self.scanPath(path)

    def scanPath(self, path):
        def work():
            self.state.scan(path)
        return self.runInBackground("Scanning " + path + " ...", work, lambda result: self.refresh())

    def rescan(self):
        if self.state.explorer.root is None:
            return False
        return self.runInBackground("Scanning again ...", self.state.rescan, lambda result: self.refresh())

    def goBack(self):
        if self.state.explorer.goBack():
            self.refresh()

    def goForward(self):
        if self.state.explorer.goForward():
            self.refresh()

    def undoLast(self):
        return self.runInBackground("Undoing ...", lambda: undo(self.state), self.undone)

    def undone(self, result):
        self.spacePage.forgetDuplicates()
        self.refresh()
        if result.undone > 0:
            self.statusBar().showMessage("Undone: " + result.label, 5000)
        else:
            self.statusBar().showMessage("Nothing was changed by undoing: " + result.label, 5000)
        if len(result.problems) > 0:
            lines = []
            for path, reason in result.problems:
                lines.append(path + "   " + reason)
            self.showLines("Problems with Undo", lines)

    # ---------------- the theme ----------------
    def showThemeText(self):
        # The text says what a click does
        self.themeAction.setText("Light theme" if self.colors.isDark else "Dark theme")

    def applyTheme(self, isDark):
        # Change the whole window now. Dots and the recent panel get their colours in refresh
        self.colors = Colors(isDark)
        self.setStyleSheet(styleSheet(self.colors))
        hints = QApplication.styleHints()
        if hasattr(hints, "setColorScheme"):         # since Qt 6.8. For the title bar and system dialogs
            hints.setColorScheme(Qt.ColorScheme.Dark if isDark else Qt.ColorScheme.Light)
        self.showThemeText()
        self.refresh()

    def switchTheme(self):
        if self.isBusy():
            return
        self.applyTheme(not self.colors.isDark)
        settings = HashMap()
        settings.put("theme", "dark" if self.colors.isDark else "light")

        def save():
            # The reason if it failed. It must not raise: the theme has changed anyway
            try:
                saveData(settingsFile, settings)
            except (OSError, ValueError) as error:
                return describeError(error)
            return ""
        self.runInBackground("Saving the theme ...", save, self.themeSaved)

    def themeSaved(self, problem):
        if problem != "":
            self.statusBar().showMessage("The theme was changed, but the choice was not saved: " + problem, 10000)

    def loadTheme(self):
        # Use the saved choice. Without a good one the window keeps the theme of the computer
        try:
            data, problem = loadData(settingsFile)
        except (OSError, ValueError) as error:       # for example locked by another program
            data, problem = None, describeError(error)
        if data is None and problem == "":
            return                                   # nothing was saved yet
        theme = data.get("theme") if isinstance(data, HashMap) else None
        if theme == "dark" or theme == "light":
            self.applyTheme(theme == "dark")
        else:
            self.statusBar().showMessage("The saved theme could not be used, so the window follows the computer.",
                                         10000)

    # ---------------- recent files and opening ----------------
    def fillRecent(self):
        self.recentList.clear()
        for node in getRecentFiles(self.state):      # newest first
            item = QListWidgetItem(node.name)
            item.setIcon(dotIcon(colorOf(kindOf(node), self.colors.isDark)))
            item.setToolTip(node.path())
            item.setData(Qt.ItemDataRole.UserRole, node)
            self.recentList.addItem(item)

    def recentClicked(self, item):
        self.openNode(item.data(Qt.ItemDataRole.UserRole))

    def openNode(self, node):
        # Open a file with the program the computer normally uses. Folders are not opened here
        try:
            openFile(self.state, node, fileSystem.openInSystem)
        except (OSError, ValueError) as error:
            self.showError("Cannot open " + node.name + ": " + describeError(error))
        self.refresh()

    # ---------------- the start ----------------
    def startUp(self):
        # Read the saved theme, bin and history, and show what they say. main.py calls it once
        self.loadTheme()
        messages = []
        for load in [loadBin, loadHistory]:          # if one fails, the other is still read
            try:
                messages += load(self.state)
            except (OSError, ValueError) as error:
                self.showError("Cannot read the saved bin or history: " + describeError(error))
        if len(messages) > 0:
            self.showLines("Notes from the last session", messages)
        self.refresh()                               # now Undo knows the last session
