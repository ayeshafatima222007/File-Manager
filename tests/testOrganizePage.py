# The page "Organize": the preview, the question, the moves, Undo, and when the preview is dropped.
# The fixtures come from testWindow. askUser is replaced by Answers, except where the dialog is tested.

from tests.testDeleteFlow import Question, answerWith, deleteByName, pathsBelow
from tests.testWindow import app, files, makeFile, rowFor, rowNames, scan, waitIdle, window

import os
import random
import time

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel

from features.fileActions import viewHistory
from features.search import searchByPrefix
from services import fileSystem
from tests.testBinPage import texts
from tests.testFileActions import lockRename
from ui.mainWindow import MainWindow
from ui.theme import Colors
from ui.widgets import ShortLabel


class Answers:
    # Takes the place of askUser and remembers every question, also if its yes button is red
    def __init__(self, answer):
        self.answer = answer
        self.asked = []
        self.isDanger = []

    def __call__(self, title, message, items, warnings, yesText, isDanger=True):
        self.asked.append(Question(title, message, items, warnings, yesText))
        self.isDanger.append(isDanger)
        return self.answer


def makeDated(folder, name, month, text="data"):
    path = makeFile(folder, name, text)
    seconds = time.mktime((2026, month, 15, 12, 0, 0, 0, 0, -1))
    os.utime(path, (seconds, seconds))


@pytest.fixture
def mixed(tmp_path):
    # Images has a.jpg already. app.py uses helper.py. Two files must stay
    base = tmp_path / "mixed"
    makeDated(base, "a.jpg", 3, "new picture")
    makeDated(base, "b.jpg", 1)
    makeDated(base, "helper.py", 3, "x = 1\n")
    makeDated(base, "app.py", 1, "import helper\n")
    makeDated(base, "notes.txt", 5)
    makeDated(base, "what.xyz", 5)
    makeFile(base, "Images/a.jpg", "old picture")
    makeFile(base, "sub/inside.txt", "inside")
    makeFile(base, ".hidden", "h")
    makeFile(base, "desktop.ini", "d")
    return fileSystem.cleanPath(str(base))


def disk(folder):
    # Path -> content of every file, and None for a folder
    result = {}
    for path in pathsBelow(folder):
        full = os.path.join(folder, path)
        name = path.replace("\\", "/")
        if os.path.isdir(full):
            result[name] = None
        else:
            with open(full) as f:
                result[name] = f.read()
    return result


def treePaths(w):
    root = w.state.explorer.root
    result = []
    waiting = list(root.children)
    while waiting:
        node = waiting.pop()
        result.append(node.path()[len(root.path()) + 1:])
        waiting += node.children
    return sorted(result)


def makePreview(w, app, mode="type"):
    page = w.organizePage
    page.modeChoices.button(0 if mode == "type" else 1).click()
    page.previewButton.click()
    waitIdle(w, app)
    return page.preview


def press(w, app):
    w.organizePage.organizeButton.click()
    waitIdle(w, app)


def pressUndo(w, app):
    w.undoAction.trigger()
    waitIdle(w, app)


def expectedAfter(before, preview):
    # What the disk must hold after the preview was done
    after = dict(before)
    for name in preview.newFolders:
        after[name] = None
    for move in preview.moves:
        after[move.folderName + "/" + move.newName] = after.pop(move.node.name)
    return after


def cards(w):
    # Every card as a list of its full texts
    result = []
    grid = w.organizePage.cardArea.widget().layout()
    for i in range(grid.count()):
        card = []
        for label in grid.itemAt(i).widget().findChildren(QLabel):
            text = label.fullText if isinstance(label, ShortLabel) else label.text()
            if text != "":                           # the dot has no text
                card.append(text)
        result.append(card)
    return result


def checkDropped(w):
    page = w.organizePage
    assert page.preview is None and page.groups == []
    assert page.table.rowCount() == 0 and cards(w) == []
    assert not page.organizeButton.isEnabled() and page.organizeButton.text() == "Organize"
    assert page.stayButton.isHidden() and page.unreadLabel.isHidden() and page.cardArea.isHidden()


# ---------------- the preview ----------------
@pytest.mark.parametrize("mode", ["type", "date"])
def testThePreviewAgreesAndChangesNothing(window, app, mixed, mode):
    scan(window, app, mixed)
    before = disk(mixed)
    preview = makePreview(window, app, mode)
    page = window.organizePage
    assert window.errors == [] and preview.mode == mode and len(preview.moves) == 6
    assert disk(mixed) == before and not window.undoAction.isEnabled()
    assert [row[:3] for row in texts(page.table)] == [[m.node.name, m.folderName, m.newName] for m in preview.moves]
    shown = cards(window)
    names = [card[0] for card in shown]
    assert len(names) == len(set(names))
    assert set(names) == set(move.folderName for move in preview.moves)
    for card in shown:
        moves = [move for move in preview.moves if move.folderName == card[0]]
        assert any(text.startswith(str(len(moves)) + " file") for text in card)
        assert ("new folder" in card) == (card[0] in preview.newFolders)
        for move in moves[:3]:
            assert move.node.name in card
    assert page.organizeButton.text() == "Organize 6 files" and page.organizeButton.isEnabled()


def testTheCardsByType(window, app, mixed):
    scan(window, app, mixed)
    makePreview(window, app)
    shown = {card[0]: card for card in cards(window)}
    assert sorted(shown) == ["Code", "Documents", "Images", "Other"]
    assert "2 files · 15 B" in shown["Images"] and "new folder" not in shown["Images"]
    assert "1 file · 4 B" in shown["Other"] and "new folder" in shown["Other"]


def testALongCardSaysHowManyMore(window, app, tmp_path):
    for i in range(5):
        makeFile(tmp_path / "many", str(i) + ".txt", "x")
    scan(window, app, str(tmp_path / "many"))
    makePreview(window, app)
    assert cards(window)[0][-4:] == ["0.txt", "1.txt", "2.txt", "and 2 more"]


def testManyMonthsScroll(window, app, tmp_path):
    for month in range(1, 13):
        makeDated(tmp_path / "year", str(month) + ".txt", month)
    scan(window, app, str(tmp_path / "year"))
    window.show()
    window.nav.setCurrentRow(window.stack.indexOf(window.organizePage))
    makePreview(window, app, "date")
    app.processEvents()
    assert [card[0] for card in cards(window)] == ["2026-" + format(m, "02d") for m in range(1, 13)]
    assert window.organizePage.cardArea.verticalScrollBar().maximum() > 0


def testMarkedRows(window, app, mixed):
    scan(window, app, mixed)
    makePreview(window, app)
    colors = window.colors
    page = window.organizePage
    marks = {}
    for row in range(page.table.rowCount()):
        backgrounds = set()
        for column in range(4):
            brush = page.table.item(row, column).data(Qt.ItemDataRole.BackgroundRole)
            backgrounds.add(None if brush is None else brush.color().name())
        marks[page.table.item(row, 0).text()] = (page.table.item(row, 3).text(), backgrounds)
    assert marks["helper.py"] == ("used by app.py", {colors.dangerSoft})
    assert marks["a.jpg"] == ("name was taken", {colors.subtle})
    assert marks["b.jpg"] == ("", {None})


def testAMarkIsReallyPainted(window, app, mixed):
    scan(window, app, mixed)
    for isDark in [False, True]:
        window.applyTheme(isDark)
        makePreview(window, app)
        window.show()
        window.nav.setCurrentRow(window.stack.indexOf(window.organizePage))
        app.processEvents()
        table = window.organizePage.table
        item = [table.item(r, 2) for r in range(6) if table.item(r, 0).text() == "helper.py"][0]
        table.scrollToItem(item)
        app.processEvents()
        area = table.visualItemRect(item)
        image = table.viewport().grab().toImage()
        ratio = image.devicePixelRatio()
        pixel = image.pixelColor(int((area.right() - 3) * ratio), int((area.top() + 4) * ratio))
        assert pixel.name() == Colors(isDark).dangerSoft


def testARowWithBothNotes(window, app, tmp_path):
    base = tmp_path / "both"
    makeFile(base, "helper.py", "x = 1\n")
    makeFile(base, "app.py", "import helper\n")
    makeFile(base, "Code/helper.py", "old")
    scan(window, app, str(base))
    makePreview(window, app)
    assert ["helper.py", "Code", "helper (1).py", "name was taken, used by app.py"] in \
        texts(window.organizePage.table)


def testFilesThatStay(window, app, mixed):
    scan(window, app, mixed)
    page = window.organizePage
    assert page.stayButton.isHidden()
    preview = makePreview(window, app)
    assert page.stayLabel.text() == "2 files stay here" and not page.stayButton.isHidden()
    page.stayButton.click()
    assert window.lines[0][1] == preview.leftOut == [".hidden", "desktop.ini"]


def testFilesThatCouldNotBeRead(window, app, mixed):
    scan(window, app, mixed)
    page = window.organizePage
    makePreview(window, app)
    assert page.unreadLabel.isHidden()
    makeFile(mixed, "app.py", "x" * (5 * 1024 * 1024 + 1))       # readText refuses this one
    window.rescan()
    waitIdle(window, app)
    makePreview(window, app)
    assert not page.unreadLabel.isHidden()
    assert page.unreadLabel.text() == "1 file could not be read, so warnings may be missing."


@pytest.mark.parametrize("names, staying", [([], 0), (["sub/a.txt"], 0), ([".hidden"], 1)])
def testNothingToOrganize(window, app, tmp_path, names, staying):
    os.makedirs(tmp_path / "empty")
    for name in names:
        makeFile(tmp_path / "empty", name, "x")
    scan(window, app, str(tmp_path / "empty"))
    page = window.organizePage
    for mode in ["type", "date"]:
        assert makePreview(window, app, mode).moves == []
        assert page.messageLabel.text().startswith("Nothing to organize")
        assert not page.messageLabel.isHidden() and not page.organizeButton.isEnabled()
        assert page.stayButton.isHidden() == (staying == 0)
    page.organizeClicked()
    assert window.errors == ["Make a preview first."]


def testNoFolderOpen(window):
    page = window.organizePage
    assert not page.previewButton.isEnabled() and not page.organizeButton.isEnabled()
    assert page.pathLabel.fullText == "No folder is open."
    page.previewClicked()
    assert window.errors == ["Choose a folder first."] and not window.isBusy()


def testTheOpenFolderIsUsed(window, app, files):
    scan(window, app, files)
    window.explorerPage.openNode(rowFor(window.explorerPage, "docs"))
    assert window.organizePage.pathLabel.fullText == files + "/docs"
    assert [move.node.name for move in makePreview(window, app).moves] == ["b.pdf"]


# ---------------- organize ----------------
@pytest.mark.parametrize("mode", ["type", "date"])
def testYesMovesEveryFileWhereTheTableSaid(window, app, mixed, mode):
    scan(window, app, mixed)
    before = disk(mixed)
    preview = makePreview(window, app, mode)
    rows = texts(window.organizePage.table)
    expected = expectedAfter(before, preview)
    window.askUser = Answers(True)
    press(window, app)
    assert window.errors == [] and window.lines == []
    assert disk(mixed) == expected and treePaths(window) == sorted(expected)
    for name, folder, newName, note in rows:
        assert os.path.isfile(mixed + "/" + folder + "/" + newName)
        found = [node.path() for node in searchByPrefix(window.state, newName)]
        assert mixed + "/" + folder + "/" + newName in found
    folders = set(row[1] for row in rows)
    assert folders <= set(rowNames(window.explorerPage)) and "b.jpg" not in rowNames(window.explorerPage)
    biggest = [node.path() for node in window.spacePage.biggest]
    assert mixed + "/" + preview.moves[0].folderName + "/" + preview.moves[0].newName in biggest
    assert window.statusBar().currentMessage().startswith("Moved 6 files.")
    assert window.binPage.historyTable.rowCount() == 1
    checkDropped(window)


def testNoChangesNothing(window, app, mixed):
    scan(window, app, mixed)
    before = disk(mixed)
    preview = makePreview(window, app)
    window.askUser = Answers(False)
    press(window, app)
    assert len(window.askUser.asked) == 1 and disk(mixed) == before
    assert window.organizePage.preview is preview                # the user can still say yes later
    assert not window.undoAction.isEnabled()


@pytest.mark.parametrize("mode", ["type", "date"])
@pytest.mark.parametrize("restart", [False, True])
def testOneUndoBringsEverythingBack(window, app, mixed, mode, restart):
    scan(window, app, mixed)
    before = disk(mixed)
    makePreview(window, app, mode)
    window.askUser = Answers(True)
    press(window, app)
    assert disk(mixed) != before
    w = window
    if restart:
        w = MainWindow()
        w.errors = []
        w.lines = []
        w.showError = lambda text: w.errors.append(text)
        w.showLines = lambda title, lines: w.lines.append(lines)
        w.startUp()
        scan(w, app, mixed)
    pressUndo(w, app)
    assert w.errors == [] and w.lines == []
    assert disk(mixed) == before and treePaths(w) == sorted(before)
    assert not w.undoAction.isEnabled()
    if restart:
        w.close()


def changeFile(folder):
    os.rename(folder + "/b.jpg", folder + "/c.jpg")


def addFile(folder):
    makeFile(folder, "late.txt", "late")


def addInTarget(folder):
    makeFile(folder, "Images/b.jpg", "late")


@pytest.mark.parametrize("change", [changeFile, addFile, addInTarget])
def testAChangeByAnotherProgramStopsEverything(window, app, mixed, change):
    scan(window, app, mixed)
    makePreview(window, app)
    change(mixed)
    before = disk(mixed)
    window.askUser = Answers(True)
    press(window, app)
    assert len(window.errors) == 1 and "the folder has changed" in window.errors[0]
    assert disk(mixed) == before and viewHistory(window.state) == []
    checkDropped(window)
    window.rescan()
    waitIdle(window, app)
    makePreview(window, app)
    press(window, app)
    assert len(window.errors) == 1 and window.statusBar().currentMessage().startswith("Moved")


def testOneFileThatCannotBeMoved(window, app, mixed, monkeypatch):
    scan(window, app, mixed)
    expected = expectedAfter(disk(mixed), makePreview(window, app))
    lockRename(monkeypatch, "b.jpg")
    window.askUser = Answers(True)
    press(window, app)
    expected["b.jpg"] = expected.pop("Images/b.jpg")
    assert window.errors == [] and disk(mixed) == expected
    title, lines = window.lines[0]
    assert title == "Files that could not be moved" and len(lines) == 1
    assert mixed + "/b.jpg" in lines[0] and "in use" in lines[0]
    assert window.statusBar().currentMessage().startswith("Moved 5 files.")


# ---------------- when the preview is dropped ----------------
def testThePreviewStaysAfterItWasMade(window, app, mixed):
    scan(window, app, mixed)
    preview = makePreview(window, app)
    for i in range(20):
        app.processEvents()
    assert window.organizePage.preview is preview and window.organizePage.table.rowCount() == 6


def rescanNow(w, app):
    w.rescan()


def deleteNow(w, app):
    w.askUser = Answers(True)
    deleteByName(w, app, "notes.txt")


def undoNow(w, app):
    w.undoAction.trigger()


def openSub(w, app):
    w.explorerPage.openNode(rowFor(w.explorerPage, "sub"))


def otherMode(w, app):
    w.organizePage.modeChoices.button(1).click()


@pytest.mark.parametrize("act", [rescanNow, deleteNow, undoNow, openSub, otherMode])
def testThePreviewIsDropped(window, app, mixed, act):
    scan(window, app, mixed)
    window.askUser = Answers(True)
    deleteByName(window, app, "what.xyz")                        # something that Undo can take back
    assert makePreview(window, app) is not None
    act(window, app)
    waitIdle(window, app)
    assert window.errors == []
    checkDropped(window)


# ---------------- the question ----------------
def testTheQuestionWithWarnings(window, app, mixed):
    scan(window, app, mixed)
    makePreview(window, app)
    window.askUser = Answers(False)
    press(window, app)
    question = window.askUser.asked[0]
    assert question.title == "Organize 6 files" and question.yesText == "Organize anyway"
    root = window.state.explorer.root
    codeSize = root.findChild("app.py").size + root.findChild("helper.py").size      # line ends differ by system
    assert question.items == [("Code", "2 files", str(codeSize) + " B"), ("Documents", "1 file", "4 B"),
                              ("Images", "2 files", "15 B"), ("Other", "1 file", "4 B")]
    assert question.warnings[1:] == ["helper.py: used by app.py"]
    assert "overwritten" in question.message and "One Undo" in question.message
    assert window.askUser.isDanger == [True]


def testTheQuestionWithoutWarnings(window, app, files):
    scan(window, app, files)
    makePreview(window, app)
    window.askUser = Answers(False)
    press(window, app)
    question = window.askUser.asked[0]
    assert question.warnings == [] and question.yesText == "Organize"
    assert window.askUser.isDanger == [False]


@pytest.mark.parametrize("options, name", [({}, "danger"), ({"isDanger": True}, "danger"),
                                           ({"isDanger": False}, "")])
def testOnlyTheOrganizeQuestionIsNotRed(window, options, name):
    seen = []

    def look(dialog):
        seen.append((dialog.yesButton.objectName(), dialog.cancelButton.isDefault(),
                     dialog.yesButton.autoDefault()))
    answerWith(look)
    assert window.askUser("Title", "Message", [("a", "b", "c")], [], "Yes", **options) is False
    assert seen == [(name, True, False)]


# ---------------- many folders ----------------
def testRandomFolders(window, app, tmp_path):
    rng = random.Random(12)
    window.askUser = Answers(True)
    endings = [".jpg", ".PNG", ".txt", ".pdf", ".py", ".zip", ".xyz", ""]
    folders = ["Images", "documents", "Code", "Other", "2026-03", "sub"]
    for number in range(30):
        base = tmp_path / ("random" + str(number))
        for i in range(rng.randint(1, 10)):
            name = rng.choice("abc") + rng.choice(["", " (1)"]) + rng.choice(endings)
            makeDated(base, name, rng.randint(1, 5), str(i))
            if rng.random() < 0.4:                               # the name is taken in a target folder
                makeFile(base, rng.choice(folders) + "/" + name, "old" + str(i))
        folder = fileSystem.cleanPath(str(base))
        scan(window, app, folder)
        before = disk(folder)
        preview = makePreview(window, app, rng.choice(["type", "date"]))
        expected = expectedAfter(before, preview)
        assert len(expected) == len(before) + len(preview.newFolders)     # no two files at one place
        press(window, app)
        assert disk(folder) == expected and treePaths(window) == sorted(expected)
        pressUndo(window, app)
        assert disk(folder) == before and treePaths(window) == sorted(before)
        assert window.errors == [] and window.lines == []


def testThePagesDoNotMakeTheWindowHigher(window, app, mixed):
    scan(window, app, mixed)
    window.show()
    makePreview(window, app)
    app.processEvents()
    highest = window.binPage.minimumSizeHint().height()
    assert window.organizePage.minimumSizeHint().height() <= highest
    assert [window.nav.item(row).text() for row in range(window.nav.count())] == [
        "Overview", "Explorer", "Space and duplicates", "Cleanup Advisor", "Links", "Organize", "Sort comparison",
        "Bin and history"]
