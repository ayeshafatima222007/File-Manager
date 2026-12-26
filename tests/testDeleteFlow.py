# Deleting in the window: the Remove buttons, the questions, a full bin and Undo.
# The fixtures and helpers come from testWindow. pytest finds a fixture by its name in this
# file, so importing it is enough. The real askUser is replaced by Answers, except at the end.

from tests.testWindow import app, files, makeFile, rowFor, rowNames, scan, waitIdle, window

import os
import threading

import pytest
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from features.fileActions import deleteFile
from features.safeDelete import getBinItems
from features.search import searchByPrefix
from services import fileSystem
from services.appState import AppState
from ui.confirmDialog import ConfirmDialog
from ui.deleteFlow import makeRoom, startDelete
from ui.mainWindow import MainWindow


class Question:
    def __init__(self, title, message, items, warnings, yesText):
        self.title = title
        self.message = message
        self.items = items
        self.warnings = warnings
        self.yesText = yesText


class Answers:
    # Takes the place of askUser: remembers every question and gives the answers in order.
    # The last answer is used again
    def __init__(self, *answers):
        self.answers = list(answers)
        self.asked = []
        self.threads = []

    def __call__(self, title, message, items, warnings, yesText):
        self.asked.append(Question(title, message, items, warnings, yesText))
        self.threads.append(threading.current_thread())
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def select(page, name):
    # What a click on the row does
    for row in range(len(page.nodes)):
        if page.nodes[row].name == name:
            page.table.setCurrentCell(row, 0)
            return page.nodes[row]
    raise AssertionError(name + " is not in the table")


def removeSelected(page, w, app):
    page.selectionBar.button.click()
    waitIdle(w, app)


def deleteByName(w, app, name):
    select(w.explorerPage, name)
    removeSelected(w.explorerPage, w, app)


def binNames(w):
    return [item.name for item in getBinItems(w.state)]


def pathsBelow(folder):
    result = []
    for place, folders, names in os.walk(folder):
        for name in folders + names:
            result.append(os.path.relpath(os.path.join(place, name), folder))
    return sorted(result)


@pytest.fixture
def code(tmp_path):
    # app.py uses helper.py, and main.py uses app.py
    base = tmp_path / "code"
    makeFile(base, "helper.py", "x = 1\n")
    makeFile(base, "app.py", "import helper\n")
    makeFile(base, "main.py", "import app\n")
    makeFile(base, "alone.py", "y = 2\n")
    makeFile(base, "lib/tool.py", "z = 3\n")
    makeFile(base, "page.html", '<a href="lib/tool.py">tool</a>')
    return fileSystem.cleanPath(str(base))


# ---------------- yes and no ----------------
def testDeleteWithYes(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.openNode(rowFor(page, "a.txt"))                         # now it is in the recent panel
    assert window.recentList.count() == 1
    window.askUser = Answers(True)
    deleteByName(window, app, "a.txt")
    assert window.errors == []
    assert not os.path.exists(files + "/a.txt")
    assert window.state.explorer.root.findChild("a.txt") is None
    assert "a.txt" not in rowNames(page)
    assert "a.txt" not in [node.name for node in window.spacePage.biggest]
    assert searchByPrefix(window.state, "a.txt") == []
    assert window.recentList.count() == 0
    assert binNames(window) == ["a.txt"]
    assert "a.txt" in window.statusBar().currentMessage()


def testTheQuestionShowsTheFile(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(False)
    deleteByName(window, app, "a.txt")
    question = window.askUser.asked[0]
    assert question.title == "Delete a.txt"
    assert question.items == [("a.txt", files, "5 B")]
    assert question.warnings == []
    assert question.yesText == "Move to bin"
    assert "Undo" in question.message and "emptied" in question.message
    assert window.askUser.threads == [threading.main_thread()]


def testDeleteWithNoChangesNothing(window, app, files):
    scan(window, app, files)
    before = pathsBelow(files)
    rows = rowNames(window.explorerPage)
    window.askUser = Answers(False)
    deleteByName(window, app, "a.txt")
    assert len(window.askUser.asked) == 1
    assert pathsBelow(files) == before
    assert rowNames(window.explorerPage) == rows
    assert binNames(window) == []
    assert not window.undoAction.isEnabled()


def testNothingMovesBeforeTheAnswer(window, app, files):
    scan(window, app, files)
    seen = []

    def ask(title, message, items, warnings, yesText):
        seen.append(os.path.exists(files + "/a.txt"))
        return True
    window.askUser = ask
    deleteByName(window, app, "a.txt")
    assert seen == [True]
    assert not os.path.exists(files + "/a.txt")


def testDeleteOnTheSpacePage(window, app, files):
    scan(window, app, files)
    page = window.spacePage
    page.findClicked()
    waitIdle(window, app)
    child = page.dupTree.topLevelItem(0).child(1)
    path = page.dupTree.topLevelItem(0).child(1).text(0)
    page.dupTree.setCurrentItem(child)
    window.askUser = Answers(True)
    removeSelected(page, window, app)
    assert not os.path.exists(path)
    assert page.groups == []                                     # one copy left is no duplicate
    page.biggestTable.setCurrentCell(0, 0)
    biggest = page.selectedNode()
    removeSelected(page, window, app)
    assert biggest not in page.biggest
    assert len(binNames(window)) == 2


# ---------------- what cannot be deleted ----------------
def testNothingSelected(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    window.explorerPage.removeClicked()
    window.spacePage.removeClicked()
    assert window.errors == ["Select a file or folder first."] * 2
    assert window.askUser.asked == [] and not window.isBusy()


def testTheHeadRowOfAGroupIsNotAFile(window, app, files):
    scan(window, app, files)
    page = window.spacePage
    page.findClicked()
    waitIdle(window, app)
    page.dupTree.setCurrentItem(page.dupTree.topLevelItem(0))
    assert page.selectedNode() is None
    assert not page.selectionBar.button.isEnabled()
    page.removeClicked()
    assert window.errors == ["Select a file or folder first."]


def testTheScannedFolderItselfGivesAnError(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    startDelete(window, window.state.explorer.root)
    waitIdle(window, app)
    assert len(window.errors) == 1 and "scanned folder" in window.errors[0]
    assert window.askUser.asked == []
    assert os.path.isdir(files) and not window.undoAction.isEnabled()


def testAFileRemovedByAnotherProgramAfterTheQuestion(window, app, files):
    scan(window, app, files)

    def ask(title, message, items, warnings, yesText):
        os.remove(files + "/a.txt")
        return True
    window.askUser = ask
    deleteByName(window, app, "a.txt")
    assert len(window.errors) == 1
    assert binNames(window) == [] and not window.undoAction.isEnabled()
    assert window.stack.isEnabled() and window.toolbar.isEnabled()
    window.askUser = Answers(True)
    deleteByName(window, app, "report.txt")                      # the window works again
    assert binNames(window) == ["report.txt"]


# ---------------- the selection ----------------
def testTheBarFollowsTheSelectionOnTheExplorerPage(window, app, files):
    bar = window.explorerPage.selectionBar
    assert bar.label.fullText == "Select a file or folder"
    assert not bar.button.isEnabled()
    scan(window, app, files)
    assert not bar.button.isEnabled()
    select(window.explorerPage, "a.txt")
    assert bar.label.fullText == "a.txt selected \u00b7 5 B"
    assert bar.button.isEnabled()
    select(window.explorerPage, "docs")
    assert bar.label.fullText == "docs selected \u00b7 30 B"
    window.explorerPage.table.clearSelection()
    assert bar.label.fullText == "Select a file or folder"
    assert not bar.button.isEnabled()


def testTheBarFollowsBothListsOnTheSpacePage(window, app, files):
    scan(window, app, files)
    page = window.spacePage
    bar = page.selectionBar
    assert not bar.button.isEnabled()
    page.findClicked()
    waitIdle(window, app)
    page.biggestTable.setCurrentCell(2, 0)
    assert bar.label.fullText == "c.jpg selected \u00b7 60 B"
    child = page.dupTree.topLevelItem(0).child(0)
    page.dupTree.setCurrentItem(child)                           # like the arrow keys, no click
    assert page.biggestTable.selectedItems() == []
    assert page.selectedNode() is child.data(0, Qt.ItemDataRole.UserRole)
    assert "100 B" in bar.label.fullText and bar.button.isEnabled()
    page.biggestTable.setCurrentCell(2, 0)
    assert page.dupTree.selectedItems() == []
    assert bar.label.fullText == "c.jpg selected \u00b7 60 B"
    page.dupTree.setCurrentItem(child)
    window.refresh()                                             # the tree is filled again
    assert page.selectedNode() is None
    assert not bar.button.isEnabled()


def testNoSelectionAfterADelete(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    window.spacePage.biggestTable.setCurrentCell(0, 0)
    deleteByName(window, app, "a.txt")
    for page in [window.explorerPage, window.spacePage]:
        assert page.selectedNode() is None
        assert not page.selectionBar.button.isEnabled()
    assert window.explorerPage.table.currentRow() == -1
    assert window.spacePage.biggestTable.currentRow() == -1


def testNoSelectionAfterOpeningAFolderOrANewScan(window, app, files):
    scan(window, app, files)
    page = window.explorerPage
    page.openNode(select(page, "docs"))
    assert rowNames(page) == ["b.pdf"]
    assert page.selectedNode() is None
    select(page, "b.pdf")
    window.spacePage.biggestTable.setCurrentCell(0, 0)
    window.rescan()
    waitIdle(window, app)
    assert page.selectedNode() is None
    assert window.spacePage.selectedNode() is None


def testARowThatIsOnlyCurrentIsNotSelected(window, app, files):
    # Ctrl and a click on the selected row: Qt takes the selection away, but it stays current
    scan(window, app, files)
    for page, table in [(window.explorerPage, window.explorerPage.table),
                        (window.spacePage, window.spacePage.biggestTable)]:
        table.setCurrentCell(0, 0)
        place = table.visualItemRect(table.item(0, 0)).center()
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton,
                         Qt.KeyboardModifier.ControlModifier, place)
        assert table.currentRow() == 0                           # the trap is really there
        assert page.selectedNode() is None
        assert not page.selectionBar.button.isEnabled()


# ---------------- links ----------------
def testTheWarningNamesTheFilesThatNeedIt(window, app, code):
    scan(window, app, code)
    window.askUser = Answers(False)
    deleteByName(window, app, "helper.py")
    question = window.askUser.asked[0]
    assert question.warnings == ["Other files need this one and may stop working:",
                                 "app.py uses it", "main.py needs it through app.py"]
    assert question.yesText == "Move to bin anyway"
    assert os.path.exists(code + "/helper.py")


def testAFileWithoutLinksHasNoWarning(window, app, code):
    scan(window, app, code)
    window.askUser = Answers(False)
    deleteByName(window, app, "alone.py")
    assert window.askUser.asked[0].warnings == []
    assert window.askUser.asked[0].yesText == "Move to bin"


def testAFolderWithANeededFileHasItsOwnWarning(window, app, code):
    scan(window, app, code)
    window.askUser = Answers(False)
    deleteByName(window, app, "lib")
    warnings = window.askUser.asked[0].warnings
    assert "in this folder" in warnings[0]
    assert warnings[1:] == ["page.html uses tool.py inside it"]


def testAnUnreadableFileIsNotCalledAUser(window, app, code):
    scan(window, app, code)
    os.remove(code + "/page.html")                               # so its links cannot be read
    window.askUser = Answers(False)
    deleteByName(window, app, "alone.py")
    question = window.askUser.asked[0]
    assert question.warnings == ["1 file could not be read, so this check may not be complete."]
    assert question.yesText == "Move to bin anyway"


# ---------------- undo ----------------
def testUndoBringsAFolderBack(window, app, tmp_path):
    base = fileSystem.cleanPath(str(tmp_path / "work"))
    makeFile(base, "keep.txt", "k")
    makeFile(base, "docs/one.txt", "1")
    makeFile(base, "docs/deep/two.txt", "22")
    os.makedirs(base + "/docs/empty")
    before = pathsBelow(base)
    scan(window, app, base)
    window.askUser = Answers(True)
    deleteByName(window, app, "docs")
    assert pathsBelow(base) == ["keep.txt"]
    assert "everything in it" in window.askUser.asked[0].message
    window.undoAction.trigger()
    waitIdle(window, app)
    assert pathsBelow(base) == before
    assert "docs" in rowNames(window.explorerPage)
    assert [node.name for node in searchByPrefix(window.state, "two")] == ["two.txt"]
    with open(base + "/docs/deep/two.txt") as f:
        assert f.read() == "22"


def testTheUndoButton(window, app, files):
    window.startUp()
    assert not window.undoAction.isEnabled()
    assert window.undoAction.toolTip() == "Nothing to undo"
    scan(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "a.txt")
    deleteByName(window, app, "report.txt")
    assert window.undoAction.isEnabled()
    assert window.undoAction.toolTip() == "Undo: Delete report.txt"      # the newest one
    window.undoAction.trigger()
    waitIdle(window, app)
    assert os.path.exists(files + "/report.txt")
    assert "report.txt" in rowNames(window.explorerPage)
    assert window.statusBar().currentMessage() == "Undone: Delete report.txt"
    assert window.undoAction.toolTip() == "Undo: Delete a.txt"
    window.undoAction.trigger()
    waitIdle(window, app)
    assert os.path.exists(files + "/a.txt")
    assert not window.undoAction.isEnabled()
    assert window.errors == [] and window.lines == []


def testProblemsOfAnUndoAreShown(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "a.txt")
    makeFile(files, "a.txt", "another file")                     # the name is taken now
    window.undoAction.trigger()
    waitIdle(window, app)
    title, lines = window.lines[0]
    assert len(lines) == 1
    assert lines[0].startswith(files + "/a.txt   ") and "a (1).txt" in lines[0]
    assert "a (1).txt" in rowNames(window.explorerPage)


def testUndoOfACopyAsksForANewDuplicateSearch(window, app, files):
    # The old search has dropped the group, so "No duplicate files found" would be wrong
    scan(window, app, files)
    window.spacePage.findClicked()
    waitIdle(window, app)
    window.askUser = Answers(True)
    deleteByName(window, app, "copy1.txt")
    assert window.spacePage.totalLabel.text() == "No duplicate files found."
    window.undoAction.trigger()
    waitIdle(window, app)
    assert window.spacePage.totalLabel.text() == "Press the button to look for duplicate files."


def testUndoAfterARestart(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "a.txt")
    second = MainWindow()                                        # the same appDataFolder
    assert not second.undoAction.isEnabled()                     # not read yet
    second.startUp()
    assert second.undoAction.isEnabled()
    assert second.undoAction.toolTip() == "Undo: Delete a.txt"
    second.undoAction.trigger()                                  # no folder is chosen
    waitIdle(second, app)
    assert os.path.exists(files + "/a.txt")
    assert not second.undoAction.isEnabled()
    second.close()


def testMessagesOfADamagedHistoryAreNotLost(window, app):
    makeFile(fileSystem.appDataFolder, "history.json", "this is not json")
    second = MainWindow()                                        # refresh() already runs here
    assert not second.state.history.loaded
    shown = []
    second.showLines = lambda title, lines: shown.append(lines)
    second.startUp()
    assert len(shown) == 1 and "history.json" in " ".join(shown[0])
    second.close()


def testUndoIsReadyAlsoIfTheBinCannotBeRead(window, app, files, monkeypatch):
    scan(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "a.txt")

    def fail(state):
        raise OSError("bin.json is locked")
    monkeypatch.setattr("ui.mainWindow.loadBin", fail)
    second = MainWindow()
    errors = []
    second.showError = lambda text: errors.append(text)
    second.startUp()
    assert len(errors) == 1 and "locked" in errors[0]
    assert second.undoAction.isEnabled()
    second.close()


# ---------------- the bin is full ----------------
def fullBin(w, app, files):
    # A bin for one item, with a.txt in it
    w.state = AppState(binLimit=1)
    scan(w, app, files)
    w.askUser = Answers(True)
    deleteByName(w, app, "a.txt")
    assert binNames(w) == ["a.txt"] and len(w.askUser.asked) == 1


def testFullBinWithYes(window, app, files):
    fullBin(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "report.txt")
    assert window.errors == []
    assert len(window.askUser.asked) == 2
    question = window.askUser.asked[1]
    assert question.items == [("a.txt", files, "5 B")]
    assert question.yesText == "Delete forever"
    assert "forever" in question.message and "Undo cannot" in question.message
    assert binNames(window) == ["report.txt"]
    assert len(os.listdir(fileSystem.appDataFolder + "/bin")) == 1
    assert not os.path.exists(files + "/report.txt")


def testFullBinWithNo(window, app, files):
    fullBin(window, app, files)
    window.askUser = Answers(True, False)                        # yes to delete, no to forever
    deleteByName(window, app, "report.txt")
    assert len(window.askUser.asked) == 2
    assert binNames(window) == ["a.txt"]
    assert len(os.listdir(fileSystem.appDataFolder + "/bin")) == 1
    assert os.path.exists(files + "/report.txt")
    assert "report.txt" in rowNames(window.explorerPage)


def testMakeRoomForSeveral(window, app, files):
    window.state = AppState(binLimit=3)
    scan(window, app, files)
    root = window.state.explorer.root
    for name in ["a.txt", "report.txt", "notes.pdf"]:
        deleteFile(window.state, root.findChild(name))
    window.state.bin.oldest().originalPath = ""
    ready = []
    window.askUser = Answers(False)
    makeRoom(window, 2, lambda: ready.append(1))
    waitIdle(window, app)
    assert ready == [] and window.state.bin.size == 3
    assert window.askUser.asked[0].items == [("a.txt", "place not known", "5 B"),
                                             ("report.txt", files, "7 B")]
    window.askUser = Answers(True)
    makeRoom(window, 2, lambda: ready.append(1))
    waitIdle(window, app)
    assert ready == [1] and binNames(window) == ["notes.pdf"]
    makeRoom(window, 2, lambda: ready.append(2))                 # it fits, so nobody is asked
    assert ready == [1, 2] and len(window.askUser.asked) == 1


def testIfMakingRoomFailsTheFileStays(window, app, files, monkeypatch):
    fullBin(window, app, files)

    def fail(state):
        raise OSError("the file is locked")
    monkeypatch.setattr("ui.deleteFlow.removeOldest", fail)
    deleteByName(window, app, "report.txt")
    assert window.errors == ["the file is locked"]
    assert os.path.exists(files + "/report.txt")
    assert binNames(window) == ["a.txt"]


# ---------------- a job that fails half way ----------------
def testAJobThatChangesAFileAndFailsLeavesNoOldRow(window, app, files):
    scan(window, app, files)
    node = rowFor(window.explorerPage, "a.txt")
    rowsWhenShown = []
    window.showError = lambda text: rowsWhenShown.append(rowNames(window.explorerPage))

    def work():
        deleteFile(window.state, node)
        raise OSError("the second file failed")
    window.runInBackground("Working ...", work, lambda result: None)
    waitIdle(window, app)
    assert len(rowsWhenShown) == 1
    assert "a.txt" not in rowsWhenShown[0]                       # new rows before the error box
    assert window.undoAction.isEnabled()


# ---------------- the dialog itself ----------------
def answerWith(act):
    # act(dialog) runs as soon as the dialog is open, so exec() does not block the test
    def run():
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, ConfirmDialog)
        try:
            act(dialog)
        finally:
            if dialog.isVisible():
                dialog.reject()
    QTimer.singleShot(0, run)


def ask(w, warnings=()):
    return w.askUser("Delete a.txt", "It goes to the bin.", [("a.txt", "C:/files", "5 B")],
                     list(warnings), "Move to bin")


def testCancelIsTheDefaultButton(window):
    seen = []

    def look(dialog):
        seen.append((dialog.cancelButton.isDefault(), dialog.yesButton.isDefault(),
                     dialog.yesButton.autoDefault(), dialog.warningBox))
    answerWith(look)
    assert ask(window) is False
    assert seen == [(True, False, False, None)]


@pytest.mark.parametrize("act, answer", [
    (lambda dialog: dialog.close(), False),
    (lambda dialog: QTest.keyClick(dialog, Qt.Key.Key_Escape), False),
    (lambda dialog: QTest.keyClick(dialog, Qt.Key.Key_Return), False),
    (lambda dialog: QTest.keyClick(dialog.yesButton, Qt.Key.Key_Return), False),
    (lambda dialog: dialog.cancelButton.click(), False),
    (lambda dialog: dialog.yesButton.click(), True),
], ids=["close", "escape", "enter", "enterOnYes", "cancel", "yes"])
def testOnlyTheYesButtonGivesTrue(window, act, answer):
    answerWith(act)
    assert ask(window) is answer


def testTheDialogShowsLongTextsAndManyRows(window):
    longName = "a very long name " * 20 + ".txt"
    items = [(longName, "C:/files", "5 B")] * 40
    dialog = ConfirmDialog(window, "Delete " + longName, "Message", items, ["b.py uses it"] * 40, "Yes")
    dialog.show()
    QApplication.processEvents()
    assert dialog.width() == 560 and dialog.height() < 700
    assert dialog.warningBox is not None
    label = [x for x in dialog.itemBox.findChildren(type(window.explorerPage.selectionBar.label))
             if x.fullText == longName][0]
    assert "\u2026" in label.text() and label.toolTip() == longName
    dialog.close()
