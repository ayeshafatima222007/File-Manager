# The page "Links": the table, the notes, the picture, clicks, and when the result is kept or dropped.
# The fixtures come from testWindow. askUser is replaced by Answers from testDeleteFlow.

from tests.testDeleteFlow import Answers, binNames, deleteByName
from tests.testWindow import app, files, makeFile, rowFor, scan, waitIdle, window

import os
import random
import shutil

import pytest
from PyQt6.QtCore import QEvent, QPoint, QRectF, Qt
from PyQt6.QtGui import QHelpEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QToolTip

from algorithms.treeTraversal import collectFiles
from features import dependencyCheck
from features.dependencyCheck import findCycles, formatWarning, safeDeleteOrder, showLinks
from features.fileActions import createFolder, deleteFile, moveFile, renameFile, viewHistory
from services import fileSystem
from tests.testBinPage import texts
from ui import linksPage
from ui.theme import Colors

nothingBreaks = "Nothing breaks if this file is deleted."
unreadLine = "1 file could not be read, so this check may not be complete."


@pytest.fixture
def demo(tmp_path):
    # A copy of the demo code, with the video that index.html uses and a file without links
    project = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    base = tmp_path / "demo"
    shutil.copytree(os.path.join(project, "sample_folder", "code"), str(base / "code"))
    makeFile(base, "Videos/intro.mp4", "v" * 50)
    makeFile(base, "photo.jpg", "p" * 20)
    return fileSystem.cleanPath(str(base))


def makeFolder(tmp_path, contents, name="made"):
    for path, text in contents.items():
        makeFile(tmp_path / name, path, text)
    return fileSystem.cleanPath(str(tmp_path / name))


def find(w, app):
    w.linksPage.findButton.click()
    waitIdle(w, app)
    return w.linksPage.result


def openPage(w, app, folder):
    # Scan, find the links and show the page, so real clicks work
    scan(w, app, folder)
    w.nav.setCurrentRow(w.pages.index(w.linksPage))
    w.show()
    result = find(w, app)
    assert w.errors == []
    return result


def rowOf(w, name):
    # name is a file name, or a path below the open folder
    root = w.state.explorer.root.path()
    for row in range(len(w.linksPage.nodes)):
        node = w.linksPage.nodes[row]
        if node.name == name or node.path() == root + "/" + name:
            return row
    raise AssertionError(name + " is not in the table")


def choose(w, name):
    w.linksPage.table.setCurrentCell(rowOf(w, name), 1)


def boxTexts(w, side):
    return [box.text for box in w.linksPage.picture.boxes if box.side == side]


def boxOf(w, text, side):
    for box in w.linksPage.picture.boxes:
        if box.text == text and box.side == side:
            return box
    raise AssertionError(text + " is not in the picture")


def click(w, app, point):
    QTest.mouseClick(w.linksPage.picture, Qt.MouseButton.LeftButton, pos=point)
    app.processEvents()


def breaks(w):
    return w.linksPage.breaksBox.toPlainText().split("\n")


def notes(w):
    return {row[1]: row[5] for row in texts(w.linksPage.table)}


def disk(folder):
    # Path -> content and date of every file
    result = {}
    for place, folders, names in os.walk(folder):
        for name in names:
            path = os.path.join(place, name)
            with open(path, "rb") as f:
                result[path] = (f.read(), os.stat(path).st_mtime_ns)
    return result


def pathsOf(nodes):
    return sorted(node.path() for node in nodes)


def checkSelected(w, name):
    # The row, the picture and the lines under it are all about the same file
    page = w.linksPage
    assert page.selected.name == name
    assert page.table.currentRow() == rowOf(w, name) and len(page.table.selectedItems()) == 6
    assert page.picture.boxes[0].node is page.selected and page.picture.boxes[0].side == "middle"
    expected = formatWarning(w.state, page.selected)
    if len(showLinks(w.state, page.selected).usedBy) == 0:
        expected = [nothingBreaks] + expected
    assert breaks(w) == expected


def checkBoxes(picture):
    # No boxes overlap, and all are inside the widget and below the headings
    inside = QRectF(0, 20, picture.width(), picture.height() - 20)
    for i in range(len(picture.boxes)):
        assert inside.contains(picture.boxes[i].area)
        for other in picture.boxes[i + 1:]:
            assert not picture.boxes[i].area.intersects(other.area)


def checkSide(picture, side, nodes, others):
    # The boxes of one side against the backend
    boxes = [box for box in picture.boxes if box.side == side]
    real = [box for box in boxes if box.node is not None]
    if len(real) == len(nodes):
        assert len(boxes) == len(nodes) <= 5
    else:
        assert len(real) <= 5 and len(boxes) == len(real) + 1 and boxes[-1].node is None
        assert boxes[-1].text == "and " + str(len(nodes) - len(real)) + " more"
        for node in nodes:
            assert node.name in boxes[-1].tip
    for box in real:
        assert box.node in nodes and box.tip == box.node.path()
        assert box.isBoth == (box.node in others)
    assert len(set(id(box.node) for box in real)) == len(real)


def checkPage(w):
    # Everything on the page against the backend
    state = w.state
    page = w.linksPage
    order, stuck = safeDeleteOrder(state)
    loops = findCycles(state)
    rows = texts(page.table)
    linked = [f for f in collectFiles(state.explorer.root)
              if len(showLinks(state, f).uses) + len(showLinks(state, f).usedBy) > 0]
    assert pathsOf(page.nodes) == pathsOf(linked) == pathsOf(order + stuck)
    assert [row[0] for row in rows] == [str(i + 1) for i in range(len(order))] + ["-"] * len(stuck)
    place = {page.nodes[i].path(): i for i in range(len(order))}
    for row in range(len(rows)):
        node = page.nodes[row]
        links = showLinks(state, node)
        assert rows[row][1] == node.name and rows[row][3:5] == [str(len(links.uses)), str(len(links.usedBy))]
        if row < len(order):
            assert rows[row][5] == ""
            assert all(place[user.path()] < row for user in links.usedBy)      # after all files that use it
        else:
            number = [i + 1 for i in range(len(loops)) if node in loops[i]]
            assert rows[row][5] == ("a loop needs it" if number == [] else "in loop " + str(number[0]))


# ---------------- the table ----------------
def testTheDemoCode(window, app, demo):
    openPage(window, app, demo)
    checkPage(window)
    rows = {row[1]: row for row in texts(window.linksPage.table)}
    assert len(rows) == 8 and "photo.jpg" not in rows
    assert rows["helper.py"][2:] == ["code", "0", "3", ""]
    assert rows["intro.mp4"][2:] == ["Videos", "0", "1", ""]
    assert rows["loop_a.py"] == ["-", "loop_a.py", "code", "1", "1", "in loop 1"]
    assert window.linksPage.table.item(rowOf(window, "helper.py"), 2).toolTip() == demo + "/code"
    assert window.linksPage.messageLabel.fullText == "Loop 1: loop_a.py, loop_b.py"
    assert window.linksPage.unreadLabel.isHidden()
    checkSelected(window, window.linksPage.nodes[0].name)        # the first row, so there is a picture


def testAFileThatALoopNeedsIsNotInTheLoop(window, app, tmp_path):
    openPage(window, app, makeFolder(tmp_path, {
        "a.py": "import b", "b.py": "import a\nimport shared", "shared.py": "import deep", "deep.py": "x = 1",
        "user.py": "import a",
        "x.md": "[y](y.md)", "y.md": "[z](z.md)", "z.md": "[x](x.md)"}))
    checkPage(window)
    assert notes(window) == {"a.py": "in loop 1", "b.py": "in loop 1", "shared.py": "a loop needs it",
                             "deep.py": "a loop needs it", "user.py": "", "x.md": "in loop 2",
                             "y.md": "in loop 2", "z.md": "in loop 2"}
    page = window.linksPage
    assert page.messageLabel.fullText == "Loop 1: a.py, b.py  ·  Loop 2: x.md, y.md, z.md"
    for isDark in [False, True]:                                 # only the loops are red, in both themes
        window.applyTheme(isDark)
        for row in range(len(page.nodes)):
            color = page.table.item(row, 0).background().color().name()
            isMarked = page.table.item(row, 0).background().style() != Qt.BrushStyle.NoBrush
            isLoop = page.table.item(row, 5).text().startswith("in loop")
            assert isMarked == isLoop and (not isLoop or color == Colors(isDark).dangerSoft)


def testNoLoops(window, app, tmp_path):
    openPage(window, app, makeFolder(tmp_path, {"a.py": "import b", "b.py": "x = 1"}))
    assert window.linksPage.messageLabel.fullText == "No loops found."
    assert texts(window.linksPage.table) == [["1", "a.py", "(top folder)", "1", "0", ""],
                                             ["2", "b.py", "(top folder)", "0", "1", ""]]


def testManyAndLongLoops(window, app, tmp_path):
    contents = {}
    for i in range(7):                                           # one loop of seven files
        contents["a" + str(i) + ".py"] = "import a" + str((i + 1) % 7)
    for letter in "bcde":
        contents[letter + "1.py"] = "import " + letter + "2"
        contents[letter + "2.py"] = "import " + letter + "1"
    openPage(window, app, makeFolder(tmp_path, contents))
    checkPage(window)
    assert window.linksPage.messageLabel.fullText == (
        "Loop 1: a0.py, a1.py, a2.py, a3.py, a4.py and 2 more  ·  Loop 2: b1.py, b2.py"
        "  ·  Loop 3: c1.py, c2.py  ·  and 2 more loops")


# ---------------- the picture ----------------
def testThePictureOfHelper(window, app, demo):
    openPage(window, app, demo)
    choose(window, "helper.py")
    assert boxTexts(window, "left") == ["app.py", "main.py", "notes.md"] and boxTexts(window, "right") == []
    assert boxTexts(window, "middle") == ["helper.py"]
    boxes = window.linksPage.picture.boxes
    assert [box.isBoth for box in boxes] == [False] * 4
    assert boxes[1].area.right() < boxes[0].area.left()
    choose(window, "main.py")
    assert boxTexts(window, "left") == ["app.py"] and boxTexts(window, "right") == ["helper.py"]
    assert boxOf(window, "helper.py", "right").area.left() > window.linksPage.picture.boxes[0].area.right()


def testALoopFileIsOnBothSides(window, app, demo):
    openPage(window, app, demo)
    choose(window, "loop_a.py")
    left = boxOf(window, "loop_b.py", "left")
    right = boxOf(window, "loop_b.py", "right")
    assert left.node is right.node and left.isBoth and right.isBoth


@pytest.fixture
def popular(tmp_path):
    # Twelve files use base.py. The last of them, z.py, is used by it too
    contents = {"base.py": "import z", "z.py": "import base"}
    for i in range(11):
        contents["user" + str(i) + ".py"] = "import base"
    return makeFolder(tmp_path, contents)


@pytest.mark.parametrize("size", [(1200, 720), (100, 100), (1700, 1000)])
def testManyUsers(window, app, popular, size):
    openPage(window, app, popular)
    choose(window, "base.py")
    window.resize(*size)
    app.processEvents()
    picture = window.linksPage.picture
    links = showLinks(window.state, window.linksPage.selected)
    checkBoxes(picture)
    checkSide(picture, "left", links.usedBy, links.uses)
    checkSide(picture, "right", links.uses, links.usedBy)
    assert boxTexts(window, "left")[0] == "z.py"                 # the loop does not hide in "more"
    if size == (1700, 1000):
        assert boxTexts(window, "left")[-1] == "and 7 more" and len(boxTexts(window, "left")) == 6


def testAnyHeight(window, app, popular):
    openPage(window, app, popular)
    choose(window, "base.py")
    picture = window.linksPage.picture
    links = showLinks(window.state, window.linksPage.selected)
    for height in range(picture.minimumHeight(), 320):
        picture.resize(picture.width(), height)
        checkBoxes(picture)
        checkSide(picture, "left", links.usedBy, links.uses)


def testTheSameNameInTwoFolders(window, app, tmp_path):
    openPage(window, app, makeFolder(tmp_path, {
        "one/page.md": "x", "two/page.md": "y", "all.md": "[1](one/page.md) [2](two/page.md)"}))
    choose(window, "all.md")
    boxes = [box for box in window.linksPage.picture.boxes if box.side == "right"]
    shown = window.linksPage.picture.shown
    assert [shown.get(box.node.path()) for box in boxes] == ["made/one/page.md", "made/two/page.md"]
    assert boxes[0].text != boxes[1].text and boxes[0].tip.endswith("/made/one/page.md")
    assert [texts(window.linksPage.table)[rowOf(window, name + "/page.md")][2] for name in ["one", "two"]] \
        == ["one", "two"]


def testALongNameGetsDots(window, app, tmp_path):
    name = "a_very_long_name_" * 6 + "end"
    openPage(window, app, makeFolder(tmp_path, {name + ".py": "x = 1", "a.py": "import " + name}))
    choose(window, "a.py")
    box = window.linksPage.picture.boxes[1]
    assert "…" in box.text and box.text.endswith("end.py") and box.tip.endswith("/" + name + ".py")
    assert window.linksPage.picture.fontMetrics().horizontalAdvance(box.text) <= box.area.width()


def testTheTooltipOfABox(window, app, demo, monkeypatch):
    openPage(window, app, demo)
    choose(window, "helper.py")
    picture = window.linksPage.picture
    tips = []
    monkeypatch.setattr(QToolTip, "showText", lambda place, text, widget: tips.append(text))
    for point in [boxOf(window, "app.py", "left").area.center().toPoint(), QPoint(2, 2)]:
        QApplication.sendEvent(picture, QHelpEvent(QEvent.Type.ToolTip, point, picture.mapToGlobal(point)))
    assert tips == [demo + "/code/app.py", ""]


@pytest.mark.parametrize("isDark", [False, True])
def testTheColoursFollowTheTheme(window, app, demo, isDark):
    openPage(window, app, demo)
    window.applyTheme(isDark)
    colors = Colors(isDark)
    picture = window.linksPage.picture

    def pixel(box):
        return picture.grab().toImage().pixelColor(int(box.area.left()) + 5, int(box.area.center().y())).name()
    choose(window, "loop_a.py")
    assert pixel(picture.boxes[0]) == colors.accent and pixel(picture.boxes[1]) == colors.dangerSoft
    choose(window, "helper.py")
    assert pixel(picture.boxes[1]) == colors.subtle


# ---------------- clicks ----------------
def testWalkingThroughTheGraph(window, app, demo):
    openPage(window, app, demo)
    choose(window, "helper.py")
    for name, side in [("notes.md", "left"), ("index.html", "left"), ("intro.mp4", "right"),
                       ("index.html", "left"), ("notes.md", "right"), ("helper.py", "right")]:
        click(window, app, boxOf(window, name, side).area.center().toPoint())
        checkSelected(window, name)
    assert window.errors == [] and window.opened == []


def testClicksThatDoNothing(window, app, popular):
    openPage(window, app, popular)
    choose(window, "base.py")
    picture = window.linksPage.picture
    more = [box for box in picture.boxes if box.node is None][0]
    before = picture.boxes
    for point in [more.area.center().toPoint(), picture.boxes[0].area.center().toPoint(), QPoint(2, 2),
                  QPoint(picture.width() - 3, picture.height() - 3)]:
        click(window, app, point)
        assert picture.boxes is before
        checkSelected(window, "base.py")
    point = boxOf(window, "z.py", "left").area.center().toPoint()
    QTest.mouseClick(picture, Qt.MouseButton.RightButton, pos=point)
    click(window, app, point)
    QTest.mouseDClick(picture, Qt.MouseButton.LeftButton, pos=point)           # the second half of a double click
    checkSelected(window, "z.py")


def testTheMouseShowsWhatCanBeClicked(window, app, demo):
    openPage(window, app, demo)
    choose(window, "helper.py")
    picture = window.linksPage.picture
    for point, shape in [(boxOf(window, "app.py", "left").area.center().toPoint(), Qt.CursorShape.PointingHandCursor),
                         (QPoint(2, 2), Qt.CursorShape.ArrowCursor),
                         (picture.boxes[0].area.center().toPoint(), Qt.CursorShape.ArrowCursor)]:
        QTest.mouseMove(picture, point)
        app.processEvents()
        assert picture.cursor().shape() == shape


def testNothingSelected(window, app, demo):
    openPage(window, app, demo)
    window.linksPage.table.clearSelection()
    page = window.linksPage
    assert page.selected is None and page.picture.boxes == [] and breaks(window) == [""]
    page.picture.grab()                                          # draws the text without an error
    window.refresh()
    assert page.selected is None and page.table.selectedItems() == [] and page.result is not None
    choose(window, "main.py")
    checkSelected(window, "main.py")


# ---------------- what breaks ----------------
def testWhatBreaks(window, app, demo):
    openPage(window, app, demo)
    choose(window, "helper.py")
    assert breaks(window) == ["app.py uses it", "main.py uses it", "notes.md uses it",
                              "index.html needs it through notes.md"]
    choose(window, "index.html")
    assert breaks(window) == [nothingBreaks]


def testAFileThatCannotBeRead(window, app, demo, monkeypatch):
    def locked(path):
        if path.endswith("/app.py"):
            raise OSError("in use")
        return fileSystem.readText(path)
    monkeypatch.setattr(dependencyCheck, "readText", locked)
    openPage(window, app, demo)
    page = window.linksPage
    assert not page.unreadLabel.isHidden()
    assert page.unreadLabel.text() == "1 file could not be read, so links may be missing."
    choose(window, "index.html")
    assert breaks(window) == [nothingBreaks, unreadLine]         # this line is not a broken file
    choose(window, "main.py")                                    # only app.py uses it, and we do not know that
    assert breaks(window) == [nothingBreaks, unreadLine]
    choose(window, "helper.py")
    assert breaks(window)[0] == "main.py uses it" and breaks(window)[-1] == unreadLine


# ---------------- when the result stays ----------------
def clickTheme(w, app):
    w.themeAction.trigger()


def failingJob(w, app):
    def work():
        raise OSError("the disk is gone")
    w.runInBackground("Working ...", work, lambda result: None)


def openFolder(w, app):
    w.explorerPage.openNode(rowFor(w.explorerPage, "code"))


def openFile(w, app):
    w.openNode(w.state.explorer.root.findChild("photo.jpg"))


def cancelledDelete(w, app):
    w.askUser = Answers(False)
    deleteByName(w, app, "photo.jpg")


@pytest.mark.parametrize("act", [clickTheme, failingJob, openFolder, openFile, cancelledDelete])
def testTheResultAndTheFileStay(window, app, demo, act):
    result = openPage(window, app, demo)
    choose(window, "helper.py")
    act(window, app)
    waitIdle(window, app)
    window.refresh()
    assert window.linksPage.result is result
    checkSelected(window, "helper.py")
    checkPage(window)
    assert window.errors == (["the disk is gone"] if act is failingJob else [])
    choose(window, "main.py")                                    # and the page still works
    checkSelected(window, "main.py")


# ---------------- when the result is dropped ----------------
def child(w, name):
    return w.state.explorer.root.findChild(name)


def checkDropped(w):
    page = w.linksPage
    assert page.result is None and page.selected is None and page.nodes == []
    assert page.table.rowCount() == 0 and page.picture.boxes == [] and breaks(w) == [""]
    assert page.messageLabel.fullText == "Press Find links again." and page.unreadLabel.isHidden()


def rescanNow(w, app):
    w.rescan()


def scanOther(w, app):
    w.scanPath(w.state.explorer.root.path() + "/code")


def renameNow(w, app):
    renameFile(w.state, child(w, "photo.jpg"), "new.jpg")
    w.refresh()


def moveNow(w, app):
    moveFile(w.state, child(w, "photo.jpg"), child(w, "code"))
    w.refresh()


def newFolder(w, app):
    createFolder(w.state, w.state.explorer.root, "empty")
    w.refresh()


def deleteNow(w, app):
    w.askUser = Answers(True)
    deleteByName(w, app, "photo.jpg")


def organizeNow(w, app):
    w.organizePage.previewButton.click()
    waitIdle(w, app)
    w.askUser = lambda *values, isDanger=True: True
    w.organizePage.organizeButton.click()


@pytest.mark.parametrize("act", [rescanNow, scanOther, renameNow, moveNow, newFolder, deleteNow, organizeNow])
def testTheResultIsDropped(window, app, demo, act):
    openPage(window, app, demo)
    act(window, app)
    waitIdle(window, app)
    assert window.errors == []
    checkDropped(window)
    find(window, app)                                            # and a new search is right again
    checkPage(window)


def testUndoAndRestoreDropTheResult(window, app, demo):
    openPage(window, app, demo)
    deleteNow(window, app)
    find(window, app)
    window.undoAction.trigger()
    waitIdle(window, app)
    assert os.path.exists(demo + "/photo.jpg")
    checkDropped(window)
    deleteFile(window.state, child(window, "photo.jpg"))
    window.refresh()
    find(window, app)
    window.binPage.binTable.setCurrentCell(0, 0)
    window.binPage.restoreButton.click()
    waitIdle(window, app)
    assert os.path.exists(demo + "/photo.jpg") and window.errors == []
    checkDropped(window)


def testAGraphThatWasBuiltAgainIsNotTheSame(window, app, demo):
    # The warning before a delete builds the graph again, so isReady is True. Only "is" sees the change
    result = openPage(window, app, demo)
    renameFile(window.state, child(window, "code").findChild("app.py"), "start.py")
    window.explorerPage.refresh()                                # the links page does not know it yet
    cancelledDelete(window, app)
    assert window.state.links.isReady and window.state.links.graph is not result.graph
    window.refresh()
    checkDropped(window)


def testAnOldResultNeverAsksTheBackend(window, app, demo, monkeypatch):
    # Asking would build the graph again, and that reads files in the main thread
    openPage(window, app, demo)
    renameFile(window.state, child(window, "photo.jpg"), "new.jpg")
    for name in ["formatWarning", "showLinks", "safeDeleteOrder", "findCycles"]:
        monkeypatch.setattr(linksPage, name, lambda *values: pytest.fail("the backend was asked"))
    choose(window, "helper.py")                                  # before any refresh
    checkDropped(window)
    window.refresh()
    checkDropped(window)
    assert not window.state.links.isReady and window.errors == []


def testAnotherRootPath(window, app, demo):
    # Undo can rename the open folder itself, and no hook tells us
    openPage(window, app, demo)
    window.state.explorer.root.name += "2"
    window.linksPage.refresh()
    checkDropped(window)


# ---------------- empty and errors ----------------
def testNoFolderOpen(window):
    page = window.linksPage
    assert not page.findButton.isEnabled() and page.messageLabel.fullText == "Choose a folder first."
    page.findClicked()
    assert window.errors == ["Choose a folder first."] and not window.isBusy()


def testAFolderWithoutLinks(window, app, files):
    scan(window, app, files)
    page = window.linksPage
    assert page.messageLabel.fullText == "Press Find links to see which files link to each other."
    find(window, app)
    assert page.messageLabel.fullText.startswith("No links found")
    assert page.table.rowCount() == 0 and page.selected is None and page.picture.boxes == []


def testAnErrorOfTheBackendIsShown(window, app, demo, monkeypatch):
    openPage(window, app, demo)

    def broken(state, node):
        raise ValueError("this did not work")
    monkeypatch.setattr(linksPage, "formatWarning", broken)
    choose(window, "helper.py")
    assert window.errors == ["this did not work"]


def testNothingChanges(window, app, demo):
    scan(window, app, demo)
    window.startUp()
    deleteFile(window.state, child(window, "photo.jpg"))
    window.refresh()
    before = disk(demo)
    appBefore = disk(fileSystem.appDataFolder)
    history = [group.label for group in viewHistory(window.state)]
    openPage(window, app, demo)
    for row in range(len(window.linksPage.nodes)):
        window.linksPage.table.setCurrentCell(row, 1)
        for box in list(window.linksPage.picture.boxes):
            click(window, app, box.area.center().toPoint())
    assert disk(demo) == before and disk(fileSystem.appDataFolder) == appBefore
    assert binNames(window) == ["photo.jpg"] and window.opened == []
    assert [group.label for group in viewHistory(window.state)] == history


# ---------------- many folders ----------------
def makeRandomFolder(rng, tmp_path, number):
    # Links to earlier and to later files, so there are loops, and some to files that do not exist
    paths = []
    for i in range(rng.randint(2, 11)):
        paths.append(rng.choice(["", "", "sub/"]) + "f" + str(i) + rng.choice([".py", ".py", ".md", ".html", ".jpg"]))
    contents = {}
    for path in paths:
        text = ""
        for target in rng.sample(paths, min(len(paths), rng.choice([0, 1, 1, 2, 4]))) + ["gone.md"]:
            if path.endswith(".py"):
                text += "import " + target.split("/")[-1].split(".")[0] + "\n"
            else:
                fromHere = ("../" if path.startswith("sub/") else "") + target
                text += "[x](" + fromHere + ")\n" if path.endswith(".md") else '<a href="' + fromHere + '">x</a>\n'
        contents[path] = text
    return makeFolder(tmp_path, contents, "random" + str(number))


def testRandomFolders(window, app, tmp_path):
    rng = random.Random(7)
    window.show()
    seen = set()
    for number in range(30):
        scan(window, app, makeRandomFolder(rng, tmp_path, number))
        find(window, app)
        page = window.linksPage
        checkPage(window)
        for node in page.nodes:
            page.selectFile(node)
            checkSelected(window, node.name)
            links = showLinks(window.state, node)
            checkBoxes(page.picture)
            checkSide(page.picture, "left", links.usedBy, links.uses)
            checkSide(page.picture, "right", links.uses, links.usedBy)
        for row in texts(page.table):
            seen.add(row[5])
        assert window.errors == []
    assert {"", "in loop 1", "in loop 2", "a loop needs it"} <= seen           # all kinds were really tested


# ---------------- the window ----------------
def testThePlaceOfThePage(window, app, demo):
    place = window.pages.index(window.linksPage)
    assert window.nav.item(place).text() == "Links" and window.pages[place - 1] is window.advisorPage
    openPage(window, app, demo)
    app.processEvents()
    page = window.linksPage
    assert page.minimumSizeHint().height() <= window.binPage.minimumSizeHint().height()
    assert page.minimumSizeHint().width() <= window.sortPage.minimumSizeHint().width()
