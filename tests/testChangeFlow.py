# Rename, move and new folder in the window, their dialogs, and random sessions.

from tests.testDeleteFlow import Answers, code, pathsBelow, removeSelected, select
from tests.testWindow import app, files, makeFile, rowNames, scan, waitIdle, window

import os
import random
import time

import pytest
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from algorithms.treeTraversal import collectNodes
from features.search import searchByPrefix
from services import fileSystem
from services.appState import AppState
from ui.changeDialogs import FolderDialog, NameDialog
from ui.changeFlow import startMove, startRename


def rename(w, app, name, newName):
    select(w.explorerPage, name)
    w.askName = lambda title, oldName, isFolder, yesText: newName
    w.explorerPage.renameButton.click()
    waitIdle(w, app)


def move(w, app, name, folder):
    select(w.explorerPage, name)
    w.askFolder = lambda title, node: folder
    w.explorerPage.moveButton.click()
    waitIdle(w, app)


def newFolder(w, app, name):
    w.askName = lambda title, oldName, isFolder, yesText: name
    w.explorerPage.newFolderButton.click()
    waitIdle(w, app)


def undoIt(w, app):
    w.undoAction.trigger()
    waitIdle(w, app)


def found(w, text):
    return [node.path() for node in searchByPrefix(w.state, text)]


def checkNothingSelected(w):
    page = w.explorerPage
    assert page.selectedNode() is None and page.table.currentRow() == -1
    assert not page.renameButton.isEnabled() and not page.moveButton.isEnabled()
    assert not page.selectionBar.button.isEnabled()


@pytest.fixture
def opened(window, app, files):
    scan(window, app, files)
    window.askUser = Answers(True)
    return window


# ---------------- rename ----------------
def testRenameAFile(opened, app, files):
    rename(opened, app, "a.txt", "b.txt")
    assert opened.errors == [] and opened.askUser.asked == []    # no links, so no question
    assert os.path.exists(files + "/b.txt") and not os.path.exists(files + "/a.txt")
    assert "b.txt" in rowNames(opened.explorerPage) and "a.txt" not in rowNames(opened.explorerPage)
    assert found(opened, "b.txt") == [files + "/b.txt"] and found(opened, "a.txt") == []
    assert "b.txt" in opened.statusBar().currentMessage()
    checkNothingSelected(opened)
    undoIt(opened, app)
    assert os.path.exists(files + "/a.txt") and not os.path.exists(files + "/b.txt")
    assert found(opened, "a.txt") == [files + "/a.txt"] and found(opened, "b.txt") == []
    checkNothingSelected(opened)


@pytest.mark.parametrize("newName, words", [("b?.txt", "cannot contain"), ("", "empty"),
                                            ("report.txt", "already exists")])
def testANameThatDoesNotWork(opened, app, files, newName, words):
    before = pathsBelow(files)
    rename(opened, app, "a.txt", newName)
    assert len(opened.errors) == 1 and words in opened.errors[0]
    assert pathsBelow(files) == before and "a.txt" in rowNames(opened.explorerPage)
    assert not opened.undoAction.isEnabled()


def testOnlyAnotherCapitalLetter(opened, app, files):
    rename(opened, app, "a.txt", "A.txt")
    assert opened.errors == []
    assert "A.txt" in os.listdir(files) and "a.txt" not in os.listdir(files)
    assert "A.txt" in rowNames(opened.explorerPage)
    undoIt(opened, app)
    assert "a.txt" in os.listdir(files)


def testRenameAFolder(opened, app, files):
    rename(opened, app, "docs", "papers")
    assert os.path.exists(files + "/papers/b.pdf")
    assert found(opened, "b.pdf") == [files + "/papers/b.pdf"] and found(opened, "docs") == []


def testCancelChangesNothing(opened, app, files):
    before = pathsBelow(files)
    rename(opened, app, "a.txt", None)
    move(opened, app, "a.txt", None)
    newFolder(opened, app, None)
    assert pathsBelow(files) == before and opened.errors == []
    assert not opened.undoAction.isEnabled()


def testNothingSelectedAndTheScannedFolder(opened, app, files):
    opened.explorerPage.renameClicked()
    opened.explorerPage.moveClicked()
    assert opened.errors == ["Select a file or folder first."] * 2
    for start in [startRename, startMove]:
        with pytest.raises(ValueError, match="scanned folder"):
            start(opened, opened.state.explorer.root)


# ---------------- move ----------------
def testMoveAFile(opened, app, files):
    docs = opened.state.explorer.root.findChild("docs")
    move(opened, app, "a.txt", docs)
    assert opened.errors == [] and opened.askUser.asked == []
    assert os.path.exists(files + "/docs/a.txt") and not os.path.exists(files + "/a.txt")
    assert "a.txt" not in rowNames(opened.explorerPage)
    assert found(opened, "a.txt") == [files + "/docs/a.txt"]
    assert files + "/docs/a.txt" in opened.statusBar().currentMessage()
    checkNothingSelected(opened)
    undoIt(opened, app)
    assert os.path.exists(files + "/a.txt") and "a.txt" in rowNames(opened.explorerPage)


def testMoveToATakenNameKeepsBoth(opened, app, files):
    makeFile(files, "docs/a.txt", "the other one")
    opened.rescan()
    waitIdle(opened, app)
    move(opened, app, "a.txt", opened.state.explorer.root.findChild("docs"))
    with open(files + "/docs/a.txt") as f:
        assert f.read() == "the other one"
    with open(files + "/docs/a (1).txt") as f:
        assert f.read() == "aaaaa"
    assert files + "/docs/a (1).txt" in opened.statusBar().currentMessage()


def testMoveAFolder(opened, app, files):
    move(opened, app, "deep", opened.state.explorer.root.findChild("docs"))
    assert os.path.exists(files + "/docs/deep/c.jpg") and not os.path.exists(files + "/deep")
    assert found(opened, "c.jpg") == [files + "/docs/deep/c.jpg"]
    undoIt(opened, app)
    assert os.path.exists(files + "/deep/c.jpg")


# ---------------- new folder ----------------
def testNewFolderInTheOpenFolder(opened, app, files):
    page = opened.explorerPage
    page.openNode(select(page, "docs"))
    newFolder(opened, app, "inside")
    assert os.path.isdir(files + "/docs/inside")
    assert rowNames(page) == ["b.pdf", "inside"]
    assert found(opened, "inside") == [files + "/docs/inside"]
    checkNothingSelected(opened)
    undoIt(opened, app)
    assert not os.path.exists(files + "/docs/inside") and rowNames(page) == ["b.pdf"]


def testNewFolderWithATakenName(opened, app):
    newFolder(opened, app, "docs")
    assert len(opened.errors) == 1 and "already exists" in opened.errors[0]
    assert not opened.undoAction.isEnabled()


def testWhenTheButtonsAreEnabled(window, app, files):
    page = window.explorerPage
    assert not page.newFolderButton.isEnabled()                  # no folder is open
    scan(window, app, files)
    assert page.newFolderButton.isEnabled()
    checkNothingSelected(window)
    select(page, "a.txt")
    assert page.renameButton.isEnabled() and page.moveButton.isEnabled()
    page.searchBox.setText("rep")
    assert not page.newFolderButton.isEnabled()
    page.searchBox.clear()
    assert page.newFolderButton.isEnabled()
    page.typeBox.setText("pdf")
    assert not page.newFolderButton.isEnabled()


# ---------------- links ----------------
@pytest.mark.parametrize("verb", ["Rename", "Move"])
def testAFileThatOthersNeedAsksFirst(window, app, code, verb):
    scan(window, app, code)
    before = pathsBelow(code)

    def act():
        if verb == "Rename":
            rename(window, app, "helper.py", "tools.py")
        else:
            move(window, app, "helper.py", window.state.explorer.root.findChild("lib"))
    window.askUser = Answers(False)
    act()
    question = window.askUser.asked[0]
    assert question.warnings == ["Other files need this one and may stop working:",
                                 "app.py uses it", "main.py needs it through app.py"]
    assert question.yesText == verb + " anyway"
    assert pathsBelow(code) == before and not window.undoAction.isEnabled()
    window.askUser = Answers(True)
    act()
    assert not os.path.exists(code + "/helper.py")
    assert os.path.exists(code + ("/tools.py" if verb == "Rename" else "/lib/helper.py"))


def testAFileWithoutLinksIsRenamedWithoutAQuestion(window, app, code):
    scan(window, app, code)
    window.askUser = Answers(False)
    rename(window, app, "alone.py", "single.py")
    assert window.askUser.asked == [] and os.path.exists(code + "/single.py")


def testAnUnreadableFileIsNoReasonToAsk(window, app, code):
    scan(window, app, code)
    os.remove(code + "/page.html")                               # so its links cannot be read
    window.askUser = Answers(False)
    rename(window, app, "alone.py", "single.py")
    assert window.askUser.asked == [] and os.path.exists(code + "/single.py")


# ---------------- the name dialog ----------------
@pytest.mark.parametrize("name, isFolder, selected", [
    ("report.final.pdf", False, "report.final"), (".gitignore", False, ".gitignore"),
    ("notes", False, "notes"), ("v1.2", True, "v1.2"), ("\U0001F600.txt", False, "\U0001F600")])
def testTheOldNameIsFilledInAndSelected(window, name, isFolder, selected):
    dialog = NameDialog(window, "Rename", name, isFolder, "Rename")
    assert dialog.name() == name and dialog.field.selectedText() == selected
    assert not dialog.yesButton.isEnabled()                      # nothing has changed yet


def testTheReasonIsShownWhileTyping(window):
    dialog = NameDialog(window, "Rename", "a.txt", False, "Rename")
    for text, words in [("a?.txt", "cannot contain ?"), ("", "empty"), ("con.txt", "reserved"),
                        ("a.txt", "already"), ("a.", "dot")]:
        dialog.field.setText(text)
        assert words in dialog.problemLabel.text() and not dialog.yesButton.isEnabled()
    dialog.field.setText("A.txt")
    assert dialog.problemLabel.text() == "" and dialog.yesButton.isEnabled()


def inDialog(kind, act):
    # act(dialog) runs as soon as the dialog is open, so exec() does not block the test
    def run():
        dialog = QApplication.activeModalWidget()
        assert isinstance(dialog, kind)
        try:
            act(dialog)
        finally:
            if dialog.isVisible():
                dialog.reject()
    QTimer.singleShot(0, run)


def typeAndPress(text, key):
    def act(dialog):
        dialog.field.selectAll()
        QTest.keyClicks(dialog.field, text)
        QTest.keyClick(dialog.field, key)
    return act


@pytest.mark.parametrize("text, key, answer", [
    ("new", Qt.Key.Key_Return, "new"), ("new", Qt.Key.Key_Escape, None),
    ("ne?w", Qt.Key.Key_Return, None)], ids=["enter", "escape", "enterWithABadName"])
def testAskName(window, text, key, answer):
    inDialog(NameDialog, typeAndPress(text, key))
    assert window.askName("New folder", "", True, "Create") == answer


# ---------------- the folder dialog ----------------
def folderRows(dialog):
    # path of the folder -> row, for all rows
    rows = {}
    waiting = [dialog.tree.topLevelItem(0)]
    while waiting:
        row = waiting.pop()
        rows[row.data(0, Qt.ItemDataRole.UserRole).path()] = row
        for i in range(row.childCount()):
            waiting.append(row.child(i))
    return rows


def testOnlyGoodFoldersCanBeChosen(window, app, tmp_path):
    base = fileSystem.cleanPath(str(tmp_path / "work"))
    makeFile(base, "one/two/three/x.txt", "x")
    makeFile(base, "one/other/y.txt", "y")
    makeFile(base, "last/z.txt", "z")
    scan(window, app, base)
    one = window.state.explorer.root.findChild("one")
    dialog = FolderDialog(window, "Move two", one.findChild("two"), window.state.explorer.root,
                          window.colors)
    rows = folderRows(dialog)
    assert sorted(rows) == sorted([base, base + "/last", base + "/one", base + "/one/other",
                                   base + "/one/two", base + "/one/two/three"])
    good = []
    for path in rows:
        dialog.tree.clearSelection()
        dialog.tree.setCurrentItem(rows[path])
        assert dialog.yesButton.isEnabled() == (dialog.selectedFolder() is not None)
        if dialog.selectedFolder() is not None:
            assert dialog.selectedFolder().path() == path
            good.append(path)
    assert sorted(good) == sorted([base, base + "/last", base + "/one/other"])
    assert "here now" in rows[base + "/one"].text(0)
    assert rows[base + "/one"].isExpanded() and not rows[base + "/one/two"].isExpanded()


@pytest.mark.parametrize("press", ["yesButton", "Escape"])
def testAskFolder(opened, press):
    root = opened.state.explorer.root

    def act(dialog):
        dialog.tree.setCurrentItem(folderRows(dialog)[root.findChild("docs").path()])
        if press == "Escape":
            QTest.keyClick(dialog, Qt.Key.Key_Escape)
        else:
            dialog.yesButton.click()
    inDialog(FolderDialog, act)
    answer = opened.askFolder("Move a.txt", root.findChild("a.txt"))
    assert answer is (root.findChild("docs") if press == "yesButton" else None)


# ---------------- random sessions ----------------
def checkTreeIsDisk(w, folder):
    root = w.state.explorer.root
    paths = []
    for node in collectNodes(root):
        if node is not root:
            paths.append(os.path.relpath(node.path(), folder))
            assert node in searchByPrefix(w.state, node.name)
    assert sorted(paths) == pathsBelow(folder)
    assert w.explorerPage.nodes == w.state.explorer.current.children
    assert w.state.nameIndex.size == len(paths)                  # and no old name is left


def contentsBelow(folder):
    result = []
    for place, folders, names in os.walk(folder):
        for name in names:
            with open(os.path.join(place, name)) as f:
                result.append(f.read())
    return result


def randomStep(w, app, rng, number):
    page = w.explorerPage
    folders = [n for n in collectNodes(w.state.explorer.root) if n.isFolder]
    kind = rng.choice(["delete", "restore", "rename", "move", "newFolder", "undo", "open"])
    if kind in ["delete", "rename", "move", "open"] and page.table.rowCount() > 0:
        row = rng.randrange(page.table.rowCount())
        page.table.setCurrentCell(row, 0)
        node = page.nodes[row]
        if kind == "delete":
            page.selectionBar.button.click()
        elif kind == "rename":
            w.askName = lambda *texts: rng.choice(["a", "b.txt", "c", "n" + str(number)])
            page.renameButton.click()
        elif kind == "move":
            w.askFolder = lambda title, moved: rng.choice(folders)
            page.moveButton.click()
        elif node.isFolder:
            page.openNode(node)
    elif kind == "open":
        w.goBack()
    elif kind == "newFolder":
        w.askName = lambda *texts: rng.choice(["a", "c", "n" + str(number)])
        page.newFolderButton.click()
    elif kind == "restore" and w.binPage.binTable.rowCount() > 0:
        w.binPage.binTable.setCurrentCell(rng.randrange(w.binPage.binTable.rowCount()), 0)
        w.binPage.restoreButton.click()
    elif kind == "undo" and w.undoAction.isEnabled():
        w.binPage.undoButton.click()
    while w.isBusy():
        app.processEvents()
        time.sleep(0.0005)
    return kind


def testRandomSessionsKeepTheTreeLikeTheDisk(window, app, tmp_path, monkeypatch):
    rng = random.Random(11)
    window.askUser = Answers(True)
    done = set()
    for session in range(100):
        place = fileSystem.cleanPath(str(tmp_path / str(session)))
        monkeypatch.setattr(fileSystem, "appDataFolder", place + "/appData")
        for name in ["a/x.txt", "a/c/y.txt", "b.txt", "z.txt"]:
            makeFile(place + "/work", name, name)
        window.state = AppState()
        scan(window, app, place + "/work")
        for number in range(6):
            done.add(randomStep(window, app, rng, number))
            checkTreeIsDisk(window, place + "/work")
            left = contentsBelow(place + "/work") + contentsBelow(place + "/appData/bin")
            assert sorted(left) == ["a/c/y.txt", "a/x.txt", "b.txt", "z.txt"]    # nothing is lost
    assert len(done) == 7
    # only names that are taken and folders that cannot be the target were refused
    for text in window.errors:
        assert "already" in text or "into itself" in text, text
