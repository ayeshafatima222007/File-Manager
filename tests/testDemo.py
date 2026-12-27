# The whole demo of the plan, played with the real buttons of the window on a copy of the demo folder.
# Only the answers are replaced: askUser by Answers. The folder is chosen with scanPath, because
# "Choose folder" opens a dialog of the system.
# The folder has about 200 MB, so it is made once, and again only if a test changed it.

import os
import shutil

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest

from features.fileActions import viewHistory
from services import fileSystem
from services.appState import AppState
from tests.testBinPage import texts
from tests.testDeleteFlow import binNames, select
from tests.testLinksPage import boxTexts, choose
from tests.testOrganizePage import Answers
from tests.testWindow import app, rowNames, scan, waitIdle, window
from tools.makeSampleFolder import makeSampleFolder
from ui.mainWindow import MainWindow

oldFiles = ["movie_copy.mp4", "IMG_0042_copy.jpg", "old_setup.exe", "big_archive.zip"]      # best first


def disk(folder):
    # Path below folder -> (size, date) of every file, and None for a folder
    result = {}
    for place, folders, names in os.walk(folder):
        for name in folders:
            result[shortPath(place, name, folder)] = None
        for name in names:
            info = os.stat(os.path.join(place, name))
            result[shortPath(place, name, folder)] = (info.st_size, info.st_mtime_ns)
    return result


def shortPath(place, name, folder):
    return os.path.relpath(os.path.join(place, name), folder).replace("\\", "/")


class DemoFolder:
    def __init__(self, path):
        self.path = path                             # with forward slashes, like the app shows it
        self.start = None                            # what disk() gave when it was made

    def make(self):
        project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        assert makeSampleFolder(os.path.join(project, "sample_folder"), self.path) == []
        self.start = disk(self.path)


@pytest.fixture(scope="module")
def madeOnce(tmp_path_factory):
    folder = DemoFolder(fileSystem.cleanPath(str(tmp_path_factory.mktemp("demo") / "demo_folder")))
    folder.make()
    yield folder
    shutil.rmtree(folder.path)                       # pytest would keep the 200 MB


@pytest.fixture
def demo(madeOnce):
    # The demo folder as it is at the start of the demo
    if disk(madeOnce.path) != madeOnce.start:
        madeOnce.make()
    return madeOnce


# ---------------- what the user does ----------------
def openApp(w, app, demo):
    # What main.py and "Choose folder" do
    w.show()
    w.startUp()
    scan(w, app, demo.path)
    assert w.errors == [] and w.lines == []


def showPage(w, app, page):
    w.nav.setCurrentRow(w.pages.index(page))
    app.processEvents()
    assert w.stack.currentWidget() is page


def pressToolbar(w, app, action):
    button = w.toolbar.widgetForAction(action)
    assert button.isEnabled()
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    waitIdle(w, app)


def press(w, app, button):
    assert button.isEnabled() and button.isVisible()
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    waitIdle(w, app)


def openFolder(w, app, name):
    # A double click on the row
    table = w.explorerPage.table
    place = table.visualItemRect(table.item(rowNames(w.explorerPage).index(name), 0)).center()
    QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=place)
    QTest.mouseDClick(table.viewport(), Qt.MouseButton.LeftButton, pos=place)
    app.processEvents()


def openedPath(w):
    # Path of the open folder below the scanned one
    explorer = w.state.explorer
    assert w.explorerPage.pathLabel.text() == explorer.current.path()
    return explorer.current.path()[len(explorer.root.path()) + 1:]


def suggest(w, app, megabytes):
    page = w.advisorPage
    showPage(w, app, page)
    page.targetBox.setValue(megabytes)
    press(w, app, page.suggestButton)
    assert [row[1] for row in texts(page.table)] == oldFiles
    assert page.sizeLabel.text() == "137.0 MB"
    assert page.targetLabel.fullText == "Target reached: found 137.0 MB."
    assert page.moveButton.text() == "Move 4 files to the bin"


def cleanUp(w, app, demo):
    # Ask for 100 MB and accept all four files
    suggest(w, app, 100)
    press(w, app, w.advisorPage.moveButton)
    assert w.askUser.asked[-1].title == "Move 4 files to the bin"
    assert sorted(binNames(w)) == sorted(oldFiles)
    left = [path.split("/")[-1] for path in disk(demo.path)]
    for name in oldFiles:
        assert name not in left
    assert len(left) == len(demo.start) - 4


def binFolder():
    return os.listdir(fileSystem.appDataFolder + "/bin")


# ---------------- the demo, step by step ----------------
def exploreStep(w, app):
    showPage(w, app, w.explorerPage)
    openFolder(w, app, "Projects")
    openFolder(w, app, "School")
    assert openedPath(w) == "Projects/School"
    pressToolbar(w, app, w.backAction)
    pressToolbar(w, app, w.backAction)
    assert openedPath(w) == "" and not w.backAction.isEnabled()
    pressToolbar(w, app, w.forwardAction)
    assert openedPath(w) == "Projects"
    pressToolbar(w, app, w.backAction)


def searchStep(w, app):
    page = w.explorerPage
    reports = ["report.pdf", "report_2024.pdf", "report_final.pdf"]
    QTest.keyClicks(page.searchBox, "rep")
    assert sorted(node.name for node in page.nodes) == reports + ["reprint_notes.txt"]
    QTest.keyClicks(page.typeBox, "pdf")
    assert sorted(node.name for node in page.nodes) == reports
    assert page.table.rowCount() == 3
    page.searchBox.clear()
    page.typeBox.clear()


def spaceStep(w, app, demo):
    page = w.spacePage
    showPage(w, app, page)
    first = texts(page.biggestTable)[0]
    assert first[0] == demo.path + "/Downloads/big_archive.zip" and first[1] == "60.0 MB"
    press(w, app, page.findButton)
    assert page.freeValue.text() == "42.0 MB"
    assert page.totalLabel.text() == "You can recover 42.0 MB"
    groups = [sorted(node.name for node in group.files) for group in page.groups]
    assert groups == [["movie.mp4", "movie_copy.mp4"], ["IMG_0042_copy.jpg", "holiday.jpg"]]


def deleteStep(w, app, demo):
    w.askUser = Answers(False)                       # Cancel
    showPage(w, app, w.explorerPage)
    openFolder(w, app, "code")
    select(w.explorerPage, "helper.py")
    press(w, app, w.explorerPage.selectionBar.button)
    assert [question.title for question in w.askUser.asked] == ["Delete helper.py"]
    assert w.askUser.asked[0].warnings == ["Other files need this one and may stop working:",
                                           "app.py uses it", "main.py uses it", "notes.md uses it",
                                           "index.html needs it through notes.md"]
    assert disk(demo.path) == demo.start
    assert binNames(w) == [] and viewHistory(w.state) == []
    pressToolbar(w, app, w.backAction)


def linksStep(w, app):
    page = w.linksPage
    showPage(w, app, page)
    press(w, app, page.findButton)
    loops = [sorted(node.name for node in loop) for loop in page.result.loops]
    assert loops == [["loop_a.py", "loop_b.py"]]
    assert page.messageLabel.fullText.startswith("Loop 1: ")
    choose(w, "helper.py")
    assert sorted(boxTexts(w, "left")) == ["app.py", "main.py", "notes.md"]
    assert boxTexts(w, "right") == []


def advisorAndUndoStep(w, app, demo):
    w.askUser = Answers(True)
    cleanUp(w, app, demo)
    page = w.binPage
    showPage(w, app, page)
    assert page.binTable.rowCount() == 4
    assert page.countCard.valueLabel.text() == "4 of 50"
    assert page.sizeCard.valueLabel.text() == "137.0 MB"
    assert len(binFolder()) == 4
    pressToolbar(w, app, w.undoAction)
    assert disk(demo.path) == demo.start
    assert page.binTable.rowCount() == 0 and binFolder() == []


def organizeStep(w, app, demo):
    showPage(w, app, w.explorerPage)
    openFolder(w, app, "Downloads")
    openFolder(w, app, "mixed")
    page = w.organizePage
    showPage(w, app, page)
    press(w, app, page.modeChoices.button(0))        # By type
    press(w, app, page.previewButton)
    assert disk(demo.path) == demo.start             # a preview changes nothing
    assert len(page.preview.moves) == 26 and len(page.groups) == 5
    assert page.organizeButton.text() == "Organize 26 files"
    press(w, app, page.organizeButton)
    mixed = os.path.join(demo.path, "Downloads", "mixed")
    folders = os.listdir(mixed)
    assert sorted(folders) == ["Archives", "Documents", "Images", "Music", "Other"]
    assert sum(len(os.listdir(os.path.join(mixed, name))) for name in folders) == 26
    pressToolbar(w, app, w.undoAction)
    assert disk(demo.path) == demo.start


def sortStep(w, app):
    page = w.sortPage
    showPage(w, app, page)
    press(w, app, page.compareButton)
    rows = texts(page.table)
    assert sorted(row[0] for row in rows) == ["Bubble sort", "Insertion sort", "Merge sort", "Quick sort",
                                              "Radix sort", "Selection sort"]
    assert [row[5] for row in rows] == ["same"] * 6


def emptyBinStep(w, app, demo):
    cleanUp(w, app, demo)
    left = disk(demo.path)
    showPage(w, app, w.binPage)
    press(w, app, w.binPage.emptyButton)
    assert w.askUser.asked[-1].title == "Empty the bin"
    assert binFolder() == [] and w.binPage.binTable.rowCount() == 0
    assert w.statusBar().currentMessage() == "Freed 137.0 MB."
    assert disk(demo.path) == left                   # only the four files are gone


def testTheWholeDemo(window, app, demo):
    openApp(window, app, demo)
    exploreStep(window, app)
    searchStep(window, app)
    spaceStep(window, app, demo)
    deleteStep(window, app, demo)
    linksStep(window, app)
    advisorAndUndoStep(window, app, demo)
    organizeStep(window, app, demo)
    sortStep(window, app)
    emptyBinStep(window, app, demo)
    assert window.errors == [] and window.lines == []


def testUndoAfterTheAppWasClosed(window, app, demo, monkeypatch):
    openApp(window, app, demo)
    window.askUser = Answers(True)
    cleanUp(window, app, demo)
    window.close()
    second = MainWindow(AppState())
    second.errors = []
    second.lines = []
    monkeypatch.setattr(second, "showError", lambda text: second.errors.append(text))
    monkeypatch.setattr(second, "showLines", lambda title, lines: second.lines.append(lines))
    openApp(second, app, demo)
    assert sorted(binNames(second)) == sorted(oldFiles)
    pressToolbar(second, app, second.undoAction)
    assert disk(demo.path) == demo.start
    assert binNames(second) == [] and binFolder() == []
    assert second.errors == [] and second.lines == []
    second.close()
