import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"          # no real window on screen

import threading
import time

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtWidgets import QApplication, QWidget

from services import fileSystem
from services.fileSystem import cleanPath
from ui.mainWindow import MainWindow


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])


def makeFile(folder, name, text):
    path = os.path.join(str(folder), name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    return path


@pytest.fixture
def files(tmp_path):
    # files/
    #   a.txt (5)  report.pdf (10)  report.txt (7)  notes.pdf (9)
    #   copy1.txt, copy2.txt (same 100 bytes)
    #   docs/ b.pdf (30)    deep/ c.jpg (60)
    base = tmp_path / "files"
    makeFile(base, "a.txt", "a" * 5)
    makeFile(base, "report.pdf", "r" * 10)
    makeFile(base, "report.txt", "t" * 7)
    makeFile(base, "notes.pdf", "n" * 9)
    makeFile(base, "copy1.txt", "x" * 100)
    makeFile(base, "copy2.txt", "x" * 100)
    makeFile(base, "docs/b.pdf", "b" * 30)
    makeFile(base, "deep/c.jpg", "c" * 60)
    return cleanPath(str(base))                      # forward slashes, like the app shows


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    monkeypatch.setattr(fileSystem, "appDataFolder", cleanPath(str(tmp_path / "appData")))
    opened = []
    monkeypatch.setattr(fileSystem, "openInSystem", lambda path: opened.append(path))
    w = MainWindow()
    w.errors = []
    w.lines = []
    w.opened = opened
    monkeypatch.setattr(w, "showError", lambda text: w.errors.append(text))
    monkeypatch.setattr(w, "showLines", lambda title, lines: w.lines.append((title, list(lines))))
    yield w
    waitIdle(w, app)
    w.close()


def waitIdle(w, app):
    end = time.time() + 15
    while w.isBusy() and time.time() < end:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()
    assert not w.isBusy()


def scan(w, app, path):
    assert w.scanPath(path)
    waitIdle(w, app)


def rowNames(page):
    names = []
    for row in range(page.table.rowCount()):
        names.append(page.table.item(row, 0).text())
    return names


def rowFor(page, name):
    for row in range(len(page.nodes)):
        if page.nodes[row].name == name:
            return page.nodes[row]
    return None


# ---------------- scanning and moving around ----------------
def testScanShowsTheFolder(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    assert page.table.rowCount() == len(window.state.explorer.root.children)
    assert "a.txt" in rowNames(page)
    assert files in page.pathLabel.text()
    assert page.table.item(0, 2).text() != ""


def testNothingIsShownBeforeAScan(window):
    assert window.explorerPage.table.rowCount() == 0
    assert not window.backAction.isEnabled()
    assert not window.forwardAction.isEnabled()
    assert not window.rescanAction.isEnabled()


def testOpenFolderBackAndForward(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    assert not window.backAction.isEnabled()
    page.openNode(rowFor(page, "docs"))
    assert rowNames(page) == ["b.pdf"]
    assert window.backAction.isEnabled() and not window.forwardAction.isEnabled()
    window.goBack()
    assert "docs" in rowNames(page)
    assert window.forwardAction.isEnabled() and not window.backAction.isEnabled()
    window.goForward()
    assert rowNames(page) == ["b.pdf"]


def testOpeningANewFolderClearsForward(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.openNode(rowFor(page, "docs"))
    window.goBack()
    page.openNode(rowFor(page, "deep"))
    assert not window.forwardAction.isEnabled()


def testRescanSeesANewFile(window, app, files):
    scan(window, app, files)
    makeFile(files, "new.txt", "hello")
    assert "new.txt" not in rowNames(window.explorerPage)
    assert window.rescan()
    waitIdle(window, app)
    assert "new.txt" in rowNames(window.explorerPage)


def testRescanWithoutAFolderDoesNothing(window):
    assert window.rescan() is False
    assert not window.isBusy()


def testScanningTheAppDataFolderShowsTheError(window, app, tmp_path):
    os.makedirs(str(tmp_path / "appData"))
    scan(window, app, str(tmp_path / "appData"))
    assert len(window.errors) == 1
    assert "belongs to the app" in window.errors[0]


def testSkippedItemsAreCountedAndListed(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    assert page.skippedButton.isHidden()
    window.state.explorer.skipped = [("C:/x/locked.txt", "cannot read: locked")]
    window.refresh()
    assert not page.skippedButton.isHidden()
    assert "1" in page.skippedLabel.text()
    page.showSkipped()
    assert window.lines[0][1] == ["C:/x/locked.txt   cannot read: locked"]


# ---------------- search ----------------
def testSearchByPrefix(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.searchBox.setText("rep")
    assert sorted(rowNames(page)) == sorted([files + "/report.pdf", files + "/report.txt"])


def testSearchByPrefixAndType(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.searchBox.setText("rep")
    page.typeBox.setText("PDF")
    assert rowNames(page) == [files + "/report.pdf"]


def testSearchByTypeOnly(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.typeBox.setText(".pdf")
    assert sorted(rowNames(page)) == sorted([files + "/report.pdf", files + "/notes.pdf", files + "/docs/b.pdf"])


def testEmptySearchShowsTheOpenFolderAgain(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    before = rowNames(page)
    page.searchBox.setText("rep")
    assert rowNames(page) != before
    page.searchBox.setText("")
    assert rowNames(page) == before


def testSearchWithNoMatchIsEmpty(window, app, files):
    scan(window, app, files)
    window.explorerPage.searchBox.setText("zzz")
    assert window.explorerPage.table.rowCount() == 0


def testSearchBeforeAnyScanDoesNotFail(window):
    window.explorerPage.searchBox.setText("rep")
    assert window.explorerPage.table.rowCount() == 0


def testSelectedNodeIsTheSelectedRow(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    assert window.selectedNode() is None
    page.table.selectRow(0)
    page.table.setCurrentCell(0, 0)
    assert window.selectedNode() is page.nodes[0]


# ---------------- recent files ----------------
def testOpeningAFileFillsTheRecentPanel(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.openNode(rowFor(page, "a.txt"))
    assert window.opened == [files + "/a.txt"]
    assert window.recentList.count() == 1
    assert window.recentList.item(0).text() == "a.txt"
    page.openNode(rowFor(page, "report.pdf"))
    assert window.recentList.item(0).text() == "report.pdf"      # newest first
    assert window.recentList.item(1).text() == "a.txt"


def testDoubleClickInTheRecentPanelOpensTheFileAgain(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.openNode(rowFor(page, "a.txt"))
    page.openNode(rowFor(page, "report.pdf"))
    window.recentClicked(window.recentList.item(1))
    assert window.opened[-1] == files + "/a.txt"
    assert window.recentList.item(0).text() == "a.txt"


def testAFileThatCannotOpenIsNotAddedAndShowsTheError(window, app, files, monkeypatch):
    scan(window, app, files)

    def fail(path):
        raise OSError("no program for this file")
    monkeypatch.setattr(fileSystem, "openInSystem", fail)
    page = window.explorerPage
    page.openNode(rowFor(page, "a.txt"))
    assert window.recentList.count() == 0
    assert "no program" in window.errors[0]


def testRecentPanelSurvivesARescan(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.openNode(rowFor(page, "a.txt"))
    window.rescan()
    waitIdle(window, app)
    assert window.recentList.count() == 1
    assert window.recentList.item(0).data(0x0100) is window.state.recent.getAll()[0]


# ---------------- space and duplicates ----------------
def testBiggestFilesAreListedBiggestFirst(window, app, files):
    scan(window, app, files)
    page = window.spacePage
    names = [n.name for n in page.biggest]
    assert sorted(names[:2]) == ["copy1.txt", "copy2.txt"]       # 100 bytes each
    assert names[2] == "c.jpg"                                   # 60 bytes
    sizes = [n.size for n in page.biggest]
    assert sizes == sorted(sizes, reverse=True)
    page.countBox.setValue(3)
    assert page.biggestTable.rowCount() == 3
    assert page.biggest[2].name == "c.jpg"


def testDuplicatesAreFoundInTheBackground(window, app, files):
    scan(window, app, files)
    page = window.spacePage
    assert page.dupTree.topLevelItemCount() == 0
    page.findClicked()
    assert window.isBusy()
    waitIdle(window, app)
    assert len(page.groups) == 1
    assert page.dupTree.topLevelItemCount() == 1
    head = page.dupTree.topLevelItem(0)
    assert head.childCount() == 2
    assert "2 copies" in head.text(0)
    assert "100 B" in page.totalLabel.text()
    child = head.child(0)
    page.dupTree.setCurrentItem(child)
    assert page.selectedNode() is child.data(0, 0x0100)
    assert page.selectedNode().name in ("copy1.txt", "copy2.txt")


def testNoDuplicatesSaysSo(window, app, tmp_path):
    base = tmp_path / "plain"
    makeFile(base, "a.txt", "aaa")
    makeFile(base, "b.txt", "bbbb")
    scan(window, app, str(base))
    window.spacePage.findClicked()
    waitIdle(window, app)
    assert window.spacePage.totalLabel.text() == "No duplicate files found."


def testDuplicatesAreClearedAfterANewScan(window, app, files):
    scan(window, app, files)
    window.spacePage.findClicked()
    waitIdle(window, app)
    assert len(window.spacePage.groups) == 1
    window.rescan()
    waitIdle(window, app)
    assert window.spacePage.groups == []
    assert window.spacePage.dupTree.topLevelItemCount() == 0


def testDuplicatesDropAFileThatHasLeft(window, app, files):
    scan(window, app, files)
    window.spacePage.findClicked()
    waitIdle(window, app)
    node = window.spacePage.groups[0].files[0]
    node.parent.removeChild(node)                    # what a delete does to the tree
    window.state.onRemoved(node)
    window.refresh()
    assert window.spacePage.groups == []             # one copy left is no duplicate
    assert window.spacePage.dupTree.topLevelItemCount() == 0
    assert node not in window.spacePage.biggest


def testFindDuplicatesBeforeAScanShowsAnError(window):
    window.spacePage.findClicked()
    assert window.errors == ["Choose a folder first."]


# ---------------- the worker thread ----------------
def testAnErrorInAJobIsShownAndTheWindowWorksAgain(window, app):
    called = []

    def work():
        raise ValueError("something went wrong")
    assert window.runInBackground("Working ...", work, lambda result: called.append(result))
    waitIdle(window, app)
    assert window.errors == ["something went wrong"]
    assert called == []
    assert window.stack.isEnabled() and window.toolbar.isEnabled()
    results = []
    assert window.runInBackground("Again ...", lambda: 42, lambda result: results.append(result))
    waitIdle(window, app)
    assert results == [42]


def testAnErrorWithNoTextShowsTheTypeName(window, app):
    def work():
        raise OSError()
    window.runInBackground("Working ...", work, lambda result: None)
    waitIdle(window, app)
    assert window.errors == ["OSError"]


def testOnlyOneJobRunsAtATimeAndTheWindowIsDisabledMeanwhile(window, app):
    gate = threading.Event()
    results = []
    assert window.runInBackground("Slow ...", lambda: gate.wait(5) and "done", lambda r: results.append(r))
    assert window.isBusy()
    assert not window.stack.isEnabled() and not window.toolbar.isEnabled()
    assert not window.recentPanel.isEnabled()
    assert window.runInBackground("Second ...", lambda: 1, lambda r: results.append("second")) is False
    gate.set()
    waitIdle(window, app)
    assert results == ["done"]
    assert window.stack.isEnabled() and window.toolbar.isEnabled() and window.recentPanel.isEnabled()


def testAJobCanStartAnotherInItsWhenDone(window, app):
    results = []

    def first(result):
        results.append(result)
        window.runInBackground("Next ...", lambda: "two", lambda r: results.append(r))
    window.runInBackground("One ...", lambda: "one", first)
    end = time.time() + 10
    while len(results) < 2 and time.time() < end:
        app.processEvents()
        time.sleep(0.005)
    waitIdle(window, app)
    assert results == ["one", "two"]


def testAnErrorInWhenDoneIsShownAndDoesNotCloseTheApp(window, app):
    def whenDone(result):
        raise ValueError("bad result")
    window.runInBackground("Working ...", lambda: 1, whenDone)
    waitIdle(window, app)
    assert window.errors == ["bad result"]
    assert not window.isBusy()


def testWorkRunsOutsideTheMainThread(window, app):
    names = []
    window.runInBackground("Working ...", lambda: threading.current_thread().name,
                           lambda r: names.append((r, threading.current_thread().name)))
    waitIdle(window, app)
    assert names[0][0] != names[0][1]


def testClosingWaitsForTheJob(window, app):
    done = []

    def work():
        time.sleep(0.2)
        done.append(1)
    window.runInBackground("Working ...", work, lambda r: None)
    window.close()
    assert done == [1]
    waitIdle(window, app)


# ---------------- pages ----------------
def testAPageAddedWithAddPageGetsRefresh(window, app, files):
    class Page(QWidget):
        def __init__(self, win):
            super().__init__()
            self.window = win
            self.count = 0

        def refresh(self):
            self.count += 1
    page = Page(window)
    window.addPage("Mine", page)
    before = page.count
    scan(window, app, files)
    assert page.count == before + 1
    window.refresh()
    assert page.count == before + 2
    assert window.nav.item(window.nav.count() - 1).text() == "Mine"


def testAPageWithoutRefreshIsFine(window):
    window.addPage("Plain", QWidget())
    window.refresh()


def testStartUpReadsTheBinAndHistory(window):
    window.startUp()
    assert window.state.bin.loaded and window.state.history.loaded
    assert window.errors == [] and window.lines == []
