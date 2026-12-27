# The page "Bin and history": restore, empty the bin, the history and its Undo button.

from tests.testDeleteFlow import Answers, binNames, deleteByName
from tests.testWindow import app, files, makeFile, rowNames, scan, waitIdle, window

import os

import pytest
from PyQt6.QtCore import Qt

from features.fileActions import createFolder, deleteFile, endGroup, renameFile, startGroup
from features.safeDelete import removeOldest, restoreFile
from features.search import searchByPrefix
from services import fileSystem
from ui.display import timeText
from ui.mainWindow import MainWindow


def texts(table):
    # All rows as lists of texts
    rows = []
    for row in range(table.rowCount()):
        rows.append([table.item(row, column).text() for column in range(table.columnCount())])
    return rows


def selectItem(w, name):
    page = w.binPage
    for row in range(len(page.items)):
        if page.items[row].name == name:
            page.binTable.setCurrentCell(row, 0)
            return page.items[row]
    raise AssertionError(name + " is not in the bin")


def restore(w, app, name):
    selectItem(w, name)
    w.binPage.restoreButton.click()
    waitIdle(w, app)


def pressUndo(w, app):
    w.binPage.undoButton.click()
    waitIdle(w, app)


@pytest.fixture
def filled(window, app, files):
    # a.txt was deleted first, then the folder docs
    scan(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "a.txt")
    deleteByName(window, app, "docs")
    return window


# ---------------- the table ----------------
def testTheRowsAreNewestFirst(filled, files):
    page = filled.binPage
    rows = texts(page.binTable)
    dates = [timeText(item.deletedAt) for item in page.items]
    assert rows == [["docs", "Folder", files, "30 B", dates[0]],
                    ["a.txt", "Documents", files, "5 B", dates[1]]]
    assert len(dates[0]) == 16
    assert page.countCard.valueLabel.text() == "2 of 50"
    assert page.sizeCard.valueLabel.text() == "35 B"


def testAnEmptyBin(window):
    window.startUp()
    page = window.binPage
    assert page.binTable.rowCount() == 0 and page.historyTable.rowCount() == 0
    assert page.countCard.valueLabel.text() == "0 of 50"
    assert not page.restoreButton.isEnabled() and not page.emptyButton.isEnabled()
    assert not page.undoButton.isEnabled()


def testNothingSelected(filled, app):
    page = filled.binPage
    assert page.selectedItem() is None and not page.restoreButton.isEnabled()
    page.restoreClicked()
    assert filled.errors == ["Select an item in the bin first."]
    selectItem(filled, "a.txt")
    assert page.restoreButton.isEnabled()
    filled.refresh()
    assert page.selectedItem() is None and page.binTable.currentRow() == -1
    assert not page.restoreButton.isEnabled()


@pytest.mark.parametrize("number", [float("nan"), 1e300, -1e300])
def testADateThatIsNoDateIsEmpty(number):
    assert timeText(number) == ""


# ---------------- restore ----------------
def testRestoreBringsTheFileBackEverywhere(filled, app, files):
    restore(filled, app, "a.txt")                                # not the newest one
    assert filled.errors == []
    with open(files + "/a.txt") as f:
        assert f.read() == "aaaaa"
    assert filled.state.explorer.root.findChild("a.txt") is not None
    assert "a.txt" in rowNames(filled.explorerPage)
    assert "a.txt" in [node.name for node in filled.spacePage.biggest]
    assert [node.name for node in searchByPrefix(filled.state, "a.txt")] == ["a.txt"]
    assert binNames(filled) == ["docs"]
    assert filled.statusBar().currentMessage() == "Restored: " + files + "/a.txt"
    assert filled.statusBar().toolTip() == filled.statusBar().currentMessage()
    assert filled.binPage.selectedItem() is None


def testRestoreAFolder(filled, app, files):
    restore(filled, app, "docs")
    assert os.path.exists(files + "/docs/b.pdf")
    assert [node.path() for node in searchByPrefix(filled.state, "b.pdf")] == [files + "/docs/b.pdf"]


def testATakenNameGivesANewName(filled, app, files):
    makeFile(files, "a.txt", "another")
    restore(filled, app, "a.txt")
    message = filled.statusBar().currentMessage()
    assert files + "/a (1).txt" in message and "taken" in message
    with open(files + "/a.txt") as f:
        assert f.read() == "another"
    assert "a (1).txt" in rowNames(filled.explorerPage)


def testAnUnknownPlaceGivesAnErrorAndTheItemStays(window, app):
    makeFile(fileSystem.appDataFolder, "bin/7_lost.txt", "lost")
    window.startUp()
    assert len(window.lines) == 1                                # loadBin tells about it
    assert texts(window.binPage.binTable)[0][2] == "place not known"
    restore(window, app, "lost.txt")
    assert len(window.errors) == 1 and "not known" in window.errors[0]
    assert binNames(window) == ["lost.txt"]
    assert os.path.exists(fileSystem.appDataFolder + "/bin/7_lost.txt")


def testAnItemOfAnotherFolderIsRestored(filled, app, files, tmp_path):
    makeFile(tmp_path / "other", "z.txt", "z")
    scan(filled, app, fileSystem.cleanPath(str(tmp_path / "other")))
    restore(filled, app, "a.txt")
    assert os.path.exists(files + "/a.txt")
    assert rowNames(filled.explorerPage) == ["z.txt"]
    assert files + "/a.txt" in filled.statusBar().currentMessage()
    assert filled.errors == []


def testRestoreOfACopyAsksForANewDuplicateSearch(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    deleteByName(window, app, "copy1.txt")
    window.spacePage.findClicked()
    waitIdle(window, app)
    assert window.spacePage.totalLabel.text() == "No duplicate files found."
    restore(window, app, "copy1.txt")
    assert window.spacePage.totalLabel.text() == "Press the button to look for duplicate files."


# ---------------- empty bin ----------------
def testEmptyBinWithNo(filled, app, files):
    filled.askUser = Answers(False)
    filled.binPage.emptyButton.click()
    waitIdle(filled, app)
    question = filled.askUser.asked[0]
    assert question.items == [("docs", files, "30 B"), ("a.txt", files, "5 B")]
    assert "forever" in question.message and "Undo cannot" in question.message
    assert "35 B" in question.message
    assert binNames(filled) == ["docs", "a.txt"]
    assert len(fileSystem.listBin()) == 2


def testEmptyBinWithYes(filled, app):
    filled.binPage.emptyButton.click()
    waitIdle(filled, app)
    assert filled.errors == [] and filled.lines == []
    assert binNames(filled) == [] and fileSystem.listBin() == []
    assert filled.statusBar().currentMessage() == "Freed 35 B."
    assert filled.binPage.binTable.rowCount() == 0
    assert not filled.binPage.emptyButton.isEnabled()


def testProblemsOfEmptyBinAreShown(filled, app, monkeypatch):
    real = fileSystem.deleteForever

    def fail(path):
        if path.endswith("a.txt"):
            raise OSError("the file is locked")
        real(path)
    monkeypatch.setattr("features.safeDelete.deleteForever", fail)
    filled.binPage.emptyButton.click()
    waitIdle(filled, app)
    title, lines = filled.lines[0]
    assert len(lines) == 1 and "a.txt" in lines[0] and "the file is locked" in lines[0]
    assert binNames(filled) == ["a.txt"]
    assert filled.statusBar().currentMessage() == "Freed 30 B."


# ---------------- the start ----------------
def testMessagesOfADamagedBinAreNotLost(window, app):
    makeFile(fileSystem.appDataFolder, "bin.json", "this is not json")
    second = MainWindow()                                        # refresh() already runs here
    second.refresh()
    assert not second.state.bin.loaded and not second.state.history.loaded
    assert second.binPage.countCard.valueLabel.text() == "-"
    shown = []
    second.showLines = lambda title, lines: shown.append(lines)
    second.startUp()
    assert len(shown) == 1 and "bin.json" in " ".join(shown[0])
    assert second.binPage.countCard.valueLabel.text() == "0 of 50"
    second.close()


def testBinAndHistoryAreThereAfterARestart(filled):
    second = MainWindow()
    second.startUp()
    assert texts(second.binPage.binTable) == texts(filled.binPage.binTable)
    assert texts(second.binPage.historyTable) == texts(filled.binPage.historyTable)
    second.close()


# ---------------- the history ----------------
def testTheHistoryIsNewestFirstWithItsCounts(window, app, files):
    scan(window, app, files)
    state = window.state
    root = state.explorer.root
    startGroup(state, "Tidy up")
    for name in ["a.txt", "report.txt", "notes.pdf"]:
        deleteFile(state, root.findChild(name))
    endGroup(state)
    createFolder(state, root, "new")
    window.refresh()
    rows = texts(window.binPage.historyTable)
    assert [[row[0], row[1], row[3]] for row in rows] == [["New folder new", "1", "Next"],
                                                         ["Tidy up", "3", ""]]
    assert len(rows[0][2]) == 16
    table = window.binPage.historyTable
    table.selectRow(1)                                           # an older entry cannot be chosen
    assert table.selectedItems() == [] and table.selectionMode() == table.SelectionMode.NoSelection


def testTheUndoButtonDoesTheSameAsTheToolbar(filled, app, files):
    assert filled.binPage.undoButton.isEnabled()
    pressUndo(filled, app)
    assert os.path.exists(files + "/docs/b.pdf") and not os.path.exists(files + "/a.txt")
    assert filled.statusBar().currentMessage() == "Undone: Delete docs"
    assert [row[0] for row in texts(filled.binPage.historyTable)] == ["Delete a.txt"]
    filled.undoAction.trigger()
    waitIdle(filled, app)
    assert os.path.exists(files + "/a.txt")
    assert filled.binPage.historyTable.rowCount() == 0 and filled.binPage.binTable.rowCount() == 0
    assert not filled.binPage.undoButton.isEnabled() and not filled.undoAction.isEnabled()


def checkNothingToTakeBack(w, label, words):
    assert w.errors == []
    title, lines = w.lines[-1]
    assert title == "Problems with Undo" and len(lines) == 1 and words in lines[0]
    assert w.statusBar().currentMessage() == "Nothing was changed by undoing: " + label
    assert label not in [row[0] for row in texts(w.binPage.historyTable)]


def testUndoAfterARestoreFromTheBin(filled, app, files):
    restore(filled, app, "docs")
    pressUndo(filled, app)
    checkNothingToTakeBack(filled, "Delete docs", "already restored")
    assert os.path.exists(files + "/docs/b.pdf")
    assert filled.binPage.undoButton.isEnabled()                 # a.txt is still there to undo


def testUndoAfterEmptyingTheBin(filled, app, files):
    filled.binPage.emptyButton.click()
    waitIdle(filled, app)
    pressUndo(filled, app)
    checkNothingToTakeBack(filled, "Delete docs", "deleted forever")
    pressUndo(filled, app)
    checkNothingToTakeBack(filled, "Delete a.txt", "deleted forever")
    assert not filled.binPage.undoButton.isEnabled()
