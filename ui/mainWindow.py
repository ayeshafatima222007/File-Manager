# The main window. It is thin: it shows data and calls the functions in features/.
# Slow work runs in a worker thread (runInBackground), one job at a time, because
# AppState has no lock. Pages for later features are added with addPage.

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QDialog, QFileDialog, QLabel, QListWidget, QListWidgetItem,
                             QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
                             QPushButton, QSplitter, QTabWidget, QToolBar, QVBoxLayout, QWidget)

from features.fileActions import loadHistory
from features.recentFiles import getRecentFiles, openFile
from features.safeDelete import loadBin
from services import fileSystem
from services.appState import AppState
from ui.explorerPage import ExplorerPage
from ui.spacePage import SpacePage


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
        self.resize(1150, 680)
        self.buildToolbar()
        self.buildCentre()
        self.buildStatusBar()
        self.explorerPage = ExplorerPage(self)
        self.spacePage = SpacePage(self)
        self.addPage("Explorer", self.explorerPage)
        self.addPage("Space and duplicates", self.spacePage)
        self.refresh()

    # ---------------- building ----------------
    def buildToolbar(self):
        self.toolbar = QToolBar("Main")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)
        self.chooseAction = self.addButton("Choose folder", self.chooseFolder)
        self.backAction = self.addButton("Back", self.goBack)
        self.forwardAction = self.addButton("Forward", self.goForward)
        self.rescanAction = self.addButton("Rescan", self.rescan)

    def addButton(self, text, handler):
        action = QAction(text, self)
        action.triggered.connect(lambda checked=False: handler())
        self.toolbar.addAction(action)
        return action

    def buildCentre(self):
        self.tabs = QTabWidget()
        self.recentList = QListWidget()
        self.recentList.itemDoubleClicked.connect(self.recentClicked)
        self.recentPanel = QWidget()
        layout = QVBoxLayout(self.recentPanel)
        title = QLabel("Recent files")
        title.setStyleSheet("font-weight: bold")
        layout.addWidget(title)
        layout.addWidget(self.recentList)
        splitter = QSplitter()
        splitter.addWidget(self.tabs)
        splitter.addWidget(self.recentPanel)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)
        self.setCentralWidget(splitter)

    def buildStatusBar(self):
        self.busyLabel = QLabel("")
        self.busyBar = QProgressBar()
        self.busyBar.setRange(0, 0)                  # a moving bar, no percentage
        self.busyBar.setMaximumWidth(160)
        self.busyLabel.hide()
        self.busyBar.hide()
        self.statusBar().addWidget(self.busyLabel)
        self.statusBar().addWidget(self.busyBar)

    # ---------------- the interface for pages ----------------
    def addPage(self, title, page):
        self.tabs.addTab(page, title)
        self.pages.append(page)

    def refresh(self):
        # Call after anything changed. Every table is filled again from the state,
        # because the nodes of an old scan are not valid after a new scan.
        explorer = self.state.explorer
        self.backAction.setEnabled(explorer.canGoBack())
        self.forwardAction.setEnabled(explorer.canGoForward())
        self.rescanAction.setEnabled(explorer.root is not None)
        self.fillRecent()
        for page in self.pages:
            if hasattr(page, "refresh"):
                page.refresh()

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

    # ---------------- the worker thread ----------------
    def setBusy(self, busy, text=""):
        self.toolbar.setEnabled(not busy)
        self.tabs.setEnabled(not busy)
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

    # ---------------- recent files and opening ----------------
    def fillRecent(self):
        self.recentList.clear()
        for node in getRecentFiles(self.state):      # newest first
            item = QListWidgetItem(node.name)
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
        # Read the saved bin and history, and show what they say. main.py calls it once
        try:
            messages = loadBin(self.state) + loadHistory(self.state)
        except (OSError, ValueError) as error:
            self.showError("Cannot read the saved bin or history: " + describeError(error))
            return
        if len(messages) > 0:
            self.showLines("Notes from the last session", messages)
