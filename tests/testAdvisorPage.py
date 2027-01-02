# The page "Cleanup Advisor": suggestions, ticks, accepting, and when the plan is kept or dropped.
# The fixtures come from testWindow. askUser is replaced by Answers from testDeleteFlow.

from tests.testDeleteFlow import Answers, binNames, deleteByName
from tests.testWindow import app, files, makeFile, rowFor, rowNames, scan, waitIdle, window

import os
import random
import time

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QStyle, QStyleOptionViewItem

from features.cleanupAdvisor import suggestCleanup
from features.explorer import formatSize
from features.fileActions import deleteFile, moveFile, renameFile, viewHistory
from features.safeDelete import getBinItems
from features.search import searchByPrefix
from services import fileSystem
from services.appState import AppState
from tests.testBinPage import texts
from tests.testFileActions import lockRename
from ui.mainWindow import MainWindow
from ui.theme import Colors

month = 30 * 24 * 60 * 60
everything = 10 ** 9                                 # a target that these small files never reach


def makeAged(folder, name, text, months):
    path = makeFile(folder, name, text)
    seconds = int(time.time()) - months * month - 3600      # an hour more, so the month is surely full
    os.utime(path, (seconds, seconds))
    return path


@pytest.fixture
def old(tmp_path):
    # The plan for everything, best first: photo_copy 53, page.html 9, old.zip 7, video.mp4 5.
    # Skipped: photo.jpg (last copy) and intro.mp4 (index.html is new, so it stays and needs it)
    base = tmp_path / "old"
    makeAged(base, "photo.jpg", "p" * 20, 3)
    makeAged(base, "pictures/photo_copy.jpg", "p" * 20, 3)
    makeAged(base, "page.html", "<video src='video.mp4'>", 9)
    makeAged(base, "video.mp4", "v" * 50, 5)
    makeAged(base, "old.zip", "z" * 30, 7)
    makeAged(base, "index.html", "<video src='intro.mp4'>", 0)
    makeAged(base, "intro.mp4", "i" * 40, 12)
    return fileSystem.cleanPath(str(base))


allNames = ["photo_copy.jpg", "page.html", "old.zip", "video.mp4"]


def suggest(w, app, target=everything):
    w.advisorPage.getSuggestions(target)
    waitIdle(w, app)
    return w.advisorPage.plan


def rowOf(w, name):
    for row in range(w.advisorPage.table.rowCount()):
        if w.advisorPage.table.item(row, 1).text() == name:
            return row
    raise AssertionError(name + " is not suggested")


def setTick(w, name, isOn):
    state = Qt.CheckState.Checked if isOn else Qt.CheckState.Unchecked
    w.advisorPage.table.item(rowOf(w, name), 0).setCheckState(state)


def shownTicks(w):
    table = w.advisorPage.table
    return [table.item(row, 0).checkState() == Qt.CheckState.Checked for row in range(table.rowCount())]


def press(w, app):
    w.advisorPage.moveButton.click()
    waitIdle(w, app)


def pressUndo(w, app):
    w.undoAction.trigger()
    waitIdle(w, app)


def disk(folder):
    # Path -> (content, date) of every file
    result = {}
    for place, folders, names in os.walk(folder):
        for name in names:
            path = os.path.join(place, name)
            with open(path, "rb") as f:
                result[fileSystem.cleanPath(path)[len(folder) + 1:]] = (f.read(), os.stat(path).st_mtime_ns)
    return result


def binState(w):
    # The records and the real files of the bin
    folder = fileSystem.appDataFolder + "/bin"
    onDisk = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    return [(item.binId, item.name) for item in getBinItems(w.state)], onDisk


def checkKept(w, plan, ticks):
    page = w.advisorPage
    assert page.plan is plan and page.ticks == ticks and shownTicks(w) == ticks
    size = sum(plan.suggestions[i].size for i in range(len(ticks)) if ticks[i])
    assert page.sizeLabel.text() == formatSize(size)
    assert page.countLabel.fullText.startswith(str(ticks.count(True)) + " of " + str(len(ticks)) + " file")


def checkDropped(w):
    page = w.advisorPage
    assert page.plan is None and page.ticks == []
    assert page.table.rowCount() == 0 and page.skippedTable.rowCount() == 0
    assert page.targetLabel.fullText == "Press Get suggestions again."
    assert page.sizeLabel.text() == "-" and page.countLabel.fullText == ""
    assert not page.moveButton.isEnabled() and page.notesLabel.isHidden()


# ---------------- the suggestions ----------------
@pytest.mark.parametrize("target", [10, 60, everything])
def testTheRowsAgreeWithTheBackend(window, app, old, target):
    scan(window, app, old)
    before = disk(old)
    expected = suggestCleanup(window.state, target)
    plan = suggest(window, app, target)
    page = window.advisorPage
    assert window.errors == [] and disk(old) == before and not window.undoAction.isEnabled()
    rows = []
    for s in expected.suggestions:
        folder = "pictures" if s.node.name == "photo_copy.jpg" else "(top folder)"
        rows.append(["", s.node.name, folder, formatSize(s.size), str(s.score), ", ".join(s.reasons)])
    assert texts(page.table) == rows
    assert texts(page.skippedTable) == [[node.name, reason] for node, reason in expected.skipped]
    assert plan.isReached == expected.isReached and shownTicks(window) == [True] * len(rows)


def testOrderScoreReasonsAndSkippedFiles(window, app, old):
    scan(window, app, old)
    suggest(window, app)
    page = window.advisorPage
    assert [row[1] for row in texts(page.table)] == allNames
    assert texts(page.table)[0][4:] == ["53", "extra copy, not changed for 3 months"]
    assert page.table.item(0, 2).toolTip() == old + "/pictures"
    assert texts(page.skippedTable) == [["photo.jpg", "one copy must stay"], ["intro.mp4", "index.html needs it"]]
    assert page.skippedTable.item(0, 0).toolTip() == old + "/photo.jpg"


def testTheTextSaysIfTheTargetWasReached(window, app, old):
    scan(window, app, old)
    page = window.advisorPage
    assert page.targetLabel.fullText == "Press Get suggestions to see what can go."
    suggest(window, app, 20)
    assert page.targetLabel.fullText == "Target reached: found 20 B."
    assert page.countLabel.fullText == "1 of 1 file ticked · you asked for 20 B"
    plan = suggest(window, app)
    assert page.targetLabel.fullText == "Target not reached: found only " + formatSize(plan.total) + "."


def testTheNumberBoxIsInMegabytes(window, app, old):
    page = window.advisorPage
    assert (page.targetBox.value(), page.targetBox.maximum()) == (100, 1000000)
    scan(window, app, old)
    page.targetBox.setValue(3)
    page.suggestButton.click()
    waitIdle(window, app)
    assert page.plan.targetSize == 3 * 1024 * 1024
    page.targetBox.setValue(1000000)                             # more than 32 bits
    page.suggestButton.click()
    waitIdle(window, app)
    assert page.plan.targetSize == 1000000 * 1024 * 1024 and window.errors == []


def testNotesAreShown(window, app, old):
    scan(window, app, old)
    suggest(window, app)
    assert window.advisorPage.notesLabel.isHidden()
    window.state = AppState(binLimit=2)
    scan(window, app, old)
    plan = suggest(window, app)
    assert len(plan.notes) == 1 and "bin holds only 2" in plan.notes[0]
    assert window.advisorPage.notesLabel.text() == plan.notes[0]
    assert not window.advisorPage.notesLabel.isHidden()


def testNothingToSuggest(window, app, tmp_path):
    makeFile(tmp_path / "new", "new.txt", "new")
    scan(window, app, str(tmp_path / "new"))
    suggest(window, app)
    page = window.advisorPage
    assert page.targetLabel.fullText.startswith("Nothing to suggest")
    assert page.sizeLabel.text() == "0 B" and page.table.rowCount() == 0
    for button in [page.moveButton, page.tickAllButton, page.untickAllButton]:
        assert not button.isEnabled()
    page.moveClicked()
    assert window.errors == ["Tick at least one file first."] and not window.isBusy()


def testNoFolderOpen(window):
    page = window.advisorPage
    assert not page.suggestButton.isEnabled() and not page.moveButton.isEnabled()
    assert page.targetLabel.fullText == "Choose a folder first."
    page.suggestClicked()
    assert window.errors == ["Choose a folder first."] and not window.isBusy()


# ---------------- the ticks ----------------
def testTheNumbersFollowTheTicks(window, app, old):
    scan(window, app, old)
    plan = suggest(window, app)
    page = window.advisorPage
    checkKept(window, plan, [True] * 4)
    assert page.moveButton.text() == "Move 4 files to the bin" and page.moveButton.isEnabled()
    assert not page.tickAllButton.isEnabled()
    setTick(window, "old.zip", False)
    checkKept(window, plan, [True, True, False, True])
    assert page.moveButton.text() == "Move 3 files to the bin"
    page.untickAllButton.click()
    checkKept(window, plan, [False] * 4)
    assert page.sizeLabel.text() == "0 B"
    assert not page.moveButton.isEnabled() and not page.untickAllButton.isEnabled()
    setTick(window, "old.zip", True)
    assert page.sizeLabel.text() == "30 B" and page.moveButton.text() == "Move 1 file to the bin"
    page.tickAllButton.click()
    checkKept(window, plan, [True] * 4)


def testARealClickOnTheBox(window, app, old):
    scan(window, app, old)
    plan = suggest(window, app)
    window.nav.setCurrentRow(window.pages.index(window.advisorPage))
    window.show()
    app.processEvents()
    table = window.advisorPage.table
    for ticks in [[False, True, True, True], [True, True, True, True]]:
        cell = QStyleOptionViewItem()
        table.itemDelegateForColumn(0).initStyleOption(cell, table.model().index(0, 0))
        cell.rect = table.visualItemRect(table.item(0, 0))
        box = table.style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, cell, table)
        QTest.mouseClick(table.viewport(), Qt.MouseButton.LeftButton, pos=box.center())
        checkKept(window, plan, ticks)


@pytest.mark.parametrize("isDark", [False, True])
def testATickedBoxLooksDifferent(window, app, old, isDark):
    scan(window, app, old)
    suggest(window, app)
    window.applyTheme(isDark)
    window.nav.setCurrentRow(window.pages.index(window.advisorPage))
    window.show()
    app.processEvents()
    table = window.advisorPage.table
    colors = Colors(isDark)
    counts = []
    for isOn in [True, False]:
        setTick(window, allNames[0], isOn)
        app.processEvents()
        image = table.viewport().grab(table.visualItemRect(table.item(0, 0))).toImage()
        filled = [(x, y) for x in range(image.width()) for y in range(image.height())
                  if image.pixelColor(x, y).name() == colors.accent]
        tick = 0
        if len(filled) > 0:                                      # look inside the box, without its round corners
            left, right = min(x for x, y in filled) + 4, max(x for x, y in filled) - 4
            top, bottom = min(y for x, y in filled) + 4, max(y for x, y in filled) - 4
            for x in range(left, right + 1):
                for y in range(top, bottom + 1):
                    tick += image.pixelColor(x, y).name() == colors.accentText
        counts.append((len(filled), tick))
    assert counts[0][0] > 100 and counts[0][1] > 5               # a filled box with a tick
    assert counts[1] == (0, 0)


# ---------------- accept ----------------
def testYesMovesExactlyTheTickedFiles(window, app, old):
    scan(window, app, old)
    before = disk(old)
    plan = suggest(window, app)
    setTick(window, "old.zip", False)
    size = formatSize(sum(s.size for s in plan.suggestions if s.node.name != "old.zip"))
    window.askUser = Answers(True)
    press(window, app)
    assert window.errors == [] and window.lines == []
    question = window.askUser.asked[0]
    assert question.items == [(s.node.name, s.path[:s.path.rfind("/")], formatSize(s.size))
                              for s in plan.suggestions if s.node.name != "old.zip"]
    assert question.yesText == "Move 3 files to the bin" and size in question.message
    assert "One Undo" in question.message and "emptied" in question.message
    assert sorted(binNames(window)) == ["page.html", "photo_copy.jpg", "video.mp4"]
    expected = dict(before)
    for name in ["page.html", "video.mp4", "pictures/photo_copy.jpg"]:
        del expected[name]
    assert disk(old) == expected                                 # photo.jpg is the copy that stays
    root = window.state.explorer.root
    assert root.findChild("page.html") is None and root.findChild("old.zip") is not None
    assert searchByPrefix(window.state, "video") == []
    assert "video.mp4" not in rowNames(window.explorerPage)
    assert "video.mp4" not in [node.name for node in window.spacePage.biggest]
    assert window.binPage.binTable.rowCount() == 3 and window.binPage.historyTable.rowCount() == 1
    assert window.statusBar().currentMessage().startswith("Moved 3 files (" + size + ") to the bin.")
    checkDropped(window)


@pytest.mark.parametrize("restart", [False, True])
def testOneUndoBringsEverythingBack(window, app, old, restart):
    scan(window, app, old)
    before = disk(old)
    suggest(window, app)
    window.askUser = Answers(True)
    press(window, app)
    assert len(disk(old)) == len(before) - 4
    w = window
    if restart:
        w = MainWindow()
        w.errors = []
        w.showError = lambda text: w.errors.append(text)
        w.startUp()
        scan(w, app, old)
    pressUndo(w, app)
    assert w.errors == [] and disk(old) == before and binNames(w) == []
    assert not w.undoAction.isEnabled()
    if restart:
        w.close()


def testNoChangesNothing(window, app, old):
    scan(window, app, old)
    before = disk(old)
    plan = suggest(window, app)
    setTick(window, "old.zip", False)
    window.askUser = Answers(False)
    press(window, app)
    assert len(window.askUser.asked) == 1 and disk(old) == before
    assert binNames(window) == [] and viewHistory(window.state) == []
    checkKept(window, plan, [True, True, False, True])


# ---------------- a file that stays needs a ticked one ----------------
def fillBin(w, app, folder, limit):
    # A full bin, with limit small new files in it
    for i in range(limit):
        makeFile(folder, "gone" + str(i) + ".txt", str(i))
    w.state = AppState(binLimit=limit)
    scan(w, app, folder)
    for i in range(limit):
        deleteFile(w.state, w.state.explorer.root.findChild("gone" + str(i) + ".txt"))
    w.refresh()


@pytest.mark.parametrize("isFull", [False, True])
def testAnUntickedUserStopsEverythingBeforeTheQuestion(window, app, old, isFull):
    # With a full bin this is the most important test: makeRoom must not delete anything forever
    if isFull:
        fillBin(window, app, old, 4)
    else:
        scan(window, app, old)
    before = disk(old)
    binBefore = binState(window)
    assert len(binBefore[0]) == len(binBefore[1]) == (4 if isFull else 0)
    history = len(viewHistory(window.state))
    plan = suggest(window, app)
    setTick(window, "page.html", False)
    window.askUser = Answers(True)                               # it would say yes to everything
    press(window, app)
    assert window.askUser.asked == []
    assert window.errors == ["video.mp4 cannot go to the bin: page.html needs it, but would stay"]
    assert disk(old) == before and binState(window) == binBefore
    assert len(viewHistory(window.state)) == history
    checkKept(window, plan, [True, False, True, True])
    setTick(window, "page.html", True)                           # now the same plan works
    press(window, app)
    assert len(window.errors) == 1 and sorted(binNames(window)) == sorted(allNames)


def testALastCopyStopsEverythingBeforeTheQuestion(window, app, old):
    # The other copy was deleted after the plan was made. makeRoom must not delete anything forever
    fillBin(window, app, old, 4)
    plan = suggest(window, app)
    window.askUser = Answers(True)
    deleteByName(window, app, "photo.jpg")                       # the bin is still full after it
    checkKept(window, plan, [True] * 4)
    before = disk(old)
    binBefore = binState(window)
    assert len(binBefore[0]) == len(binBefore[1]) == 4
    history = len(viewHistory(window.state))
    window.askUser = Answers(True)
    press(window, app)
    assert window.askUser.asked == []
    assert window.errors == ["photo_copy.jpg is the last copy now, so it must stay. "
                             "Untick it or ask for new suggestions"]
    assert disk(old) == before and binState(window) == binBefore
    assert len(viewHistory(window.state)) == history
    checkKept(window, plan, [True] * 4)
    setTick(window, "photo_copy.jpg", False)                     # now the others can go
    press(window, app)
    assert len(window.errors) == 1 and os.path.exists(old + "/pictures/photo_copy.jpg")
    assert set(["page.html", "old.zip", "video.mp4"]) <= set(binNames(window))


# ---------------- the bin is full ----------------
def testFullBinWithYes(window, app, old):
    fillBin(window, app, old, 5)
    suggest(window, app)
    setTick(window, "old.zip", False)
    window.askUser = Answers(True)
    press(window, app)
    assert window.errors == [] and len(window.askUser.asked) == 2
    assert window.askUser.asked[0].yesText == "Move 3 files to the bin"
    assert window.askUser.asked[1].yesText == "Delete forever"
    assert [item[0] for item in window.askUser.asked[1].items] == ["gone0.txt", "gone1.txt", "gone2.txt"]
    assert sorted(binNames(window)) == ["gone3.txt", "gone4.txt", "page.html", "photo_copy.jpg", "video.mp4"]
    checkDropped(window)


def testFullBinWithNo(window, app, old):
    fillBin(window, app, old, 5)
    before = disk(old)
    binBefore = binState(window)
    plan = suggest(window, app)
    window.askUser = Answers(True, False)                        # yes to the cleanup, no to forever
    press(window, app)
    assert len(window.askUser.asked) == 2 and window.errors == []
    assert disk(old) == before and binState(window) == binBefore
    checkKept(window, plan, [True] * 4)


# ---------------- problems ----------------
def testAFileChangedByAnotherProgramStays(window, app, old):
    scan(window, app, old)
    suggest(window, app)
    makeFile(old, "old.zip", "something new")
    window.askUser = Answers(True)
    press(window, app)
    title, lines = window.lines[0]
    assert title == "Files that could not be moved"
    assert lines == [old + "/old.zip   it was changed after the scan"]
    assert sorted(binNames(window)) == ["page.html", "photo_copy.jpg", "video.mp4"]
    assert disk(old)["old.zip"][0] == b"something new" and window.errors == []
    assert window.statusBar().currentMessage().startswith("Moved 3 files")


def testALockedFileIsListed(window, app, old, monkeypatch):
    scan(window, app, old)
    suggest(window, app)
    lockRename(monkeypatch, "old.zip")
    window.askUser = Answers(True)
    press(window, app)
    assert len(window.lines[0][1]) == 1 and "in use" in window.lines[0][1][0]
    assert os.path.exists(old + "/old.zip") and len(binNames(window)) == 3
    checkDropped(window)


# ---------------- when the plan stays ----------------
def clickTheme(w, app):
    w.themeAction.trigger()


def failingJob(w, app):
    def work():
        raise OSError("the disk is gone")
    w.runInBackground("Working ...", work, lambda result: None)


def openFolder(w, app):
    w.explorerPage.openNode(rowFor(w.explorerPage, "pictures"))


def openFile(w, app):
    w.openNode(w.state.explorer.root.findChild("old.zip"))


def deleteAnother(w, app):
    w.askUser = Answers(True)
    deleteByName(w, app, "index.html")


@pytest.mark.parametrize("act", [clickTheme, failingJob, openFolder, openFile, deleteAnother])
def testThePlanAndTheTicksStay(window, app, old, act):
    scan(window, app, old)
    plan = suggest(window, app)
    setTick(window, "old.zip", False)
    act(window, app)
    waitIdle(window, app)
    checkKept(window, plan, [True, True, False, True])
    assert window.errors == (["the disk is gone"] if act is failingJob else [])
    setTick(window, "page.html", False)                          # and the ticks still work
    checkKept(window, plan, [True, False, False, True])


def testFillingTheTableDoesNotTouchTheTicks(window, app, old):
    scan(window, app, old)
    suggest(window, app)
    window.advisorPage.untickAllButton.click()
    calls = []
    window.advisorPage.showTicked = lambda: calls.append(1)
    for i in range(3):
        window.advisorPage.refresh()
    assert len(calls) == 3                                       # once for each refresh, none from a signal
    assert shownTicks(window) == [False] * 4


# ---------------- when the plan is dropped ----------------
def rescanNow(w, app):
    w.rescan()


def scanOther(w, app):
    w.scanPath(w.state.explorer.root.path() + "/pictures")


def renameNow(w, app):
    renameFile(w.state, w.state.explorer.root.findChild("old.zip"), "new.zip")
    w.refresh()


def moveNow(w, app):
    root = w.state.explorer.root
    moveFile(w.state, root.findChild("old.zip"), root.findChild("pictures"))
    w.refresh()


def renameFolder(w, app):
    renameFile(w.state, w.state.explorer.root.findChild("pictures"), "images")
    w.refresh()


def deleteNow(w, app):
    w.askUser = Answers(True)
    deleteByName(w, app, "old.zip")


@pytest.mark.parametrize("act", [rescanNow, scanOther, renameNow, moveNow, renameFolder, deleteNow])
def testThePlanIsDropped(window, app, old, act):
    scan(window, app, old)
    suggest(window, app)
    act(window, app)
    waitIdle(window, app)
    assert window.errors == []
    checkDropped(window)


@pytest.mark.parametrize("act", [deleteNow, renameNow, moveNow])
def testUndoDoesNotBringTheOldPlanBack(window, app, old, act):
    scan(window, app, old)
    suggest(window, app)
    act(window, app)
    waitIdle(window, app)
    pressUndo(window, app)
    assert os.path.exists(old + "/old.zip")
    checkDropped(window)
    assert [s.node.name for s in suggest(window, app).suggestions] == allNames


def testUndoOfARenameDropsAPlanMadeAfterIt(window, app, old):
    scan(window, app, old)
    renameNow(window, app)
    suggest(window, app)
    pressUndo(window, app)
    checkDropped(window)


def testAPlanWithoutFilesDoesNotStay(window, app, old):
    # After this Undo there is a second copy again, so "Nothing to suggest" would be wrong
    os.remove(old + "/page.html")
    for name in ["old.zip", "video.mp4", "intro.mp4"]:
        os.remove(old + "/" + name)
    os.utime(old + "/photo.jpg")
    os.utime(old + "/pictures/photo_copy.jpg")
    scan(window, app, old)
    deleteFile(window.state, searchByPrefix(window.state, "photo_copy")[0])
    window.refresh()
    assert suggest(window, app).suggestions == []
    pressUndo(window, app)
    checkDropped(window)
    assert len(suggest(window, app).suggestions) == 1


# ---------------- many folders ----------------
def makeRandomFolder(rng, base):
    # Returns the links: path of a page -> paths of the files that it uses
    paths = []
    links = {}
    for i in range(rng.randint(3, 9)):
        path = rng.choice(["", "a/", "b/"]) + "f" + str(i) + rng.choice([".txt", ".jpg", ".zip"])
        makeAged(base, path, rng.choice("xyz") * rng.randint(1, 3), rng.randint(0, 9))      # many copies
        paths.append(path)
    for i in range(rng.randint(1, 4)):
        page = "page" + str(i) + ".md"
        used = rng.sample(paths, min(len(paths), rng.randint(1, 2)))
        makeAged(base, page, str(i) + "".join(" [x](" + path + ")" for path in used), rng.randint(0, 20))
        links[page] = used
        paths.append(page)                                       # a later page can use this one
    return links


def testRandomFolders(window, app, tmp_path):
    rng = random.Random(15)                                     # a seed that gives both, refused and accepted
    window.askUser = Answers(True)
    refused = accepted = 0
    for number in range(30):
        base = tmp_path / ("random" + str(number))
        links = makeRandomFolder(rng, base)
        folder = fileSystem.cleanPath(str(base))
        scan(window, app, folder)
        before = disk(folder)
        plan = suggest(window, app, rng.choice([5, 20, everything]))
        ticks = [rng.random() < 0.75 for s in plan.suggestions]
        for i in range(len(ticks)):
            setTick(window, plan.suggestions[i].node.name, ticks[i])
        if True not in ticks:
            assert not window.advisorPage.moveButton.isEnabled()
            continue
        chosen = [plan.suggestions[i].path[len(folder) + 1:] for i in range(len(ticks)) if ticks[i]]
        window.errors.clear()
        press(window, app)
        after = disk(folder)
        if len(window.errors) > 0:
            refused += 1
            assert "but would stay" in window.errors[0] and after == before
            assert binNames(window) == []
            checkKept(window, plan, ticks)
            continue
        accepted += 1
        assert window.lines == [] and sorted(before) == sorted(list(after) + chosen)
        for page in links:
            if page in after:
                assert all(path in after for path in links[page])
        left = [text for text, date in after.values()]
        for text, date in before.values():
            if isCopy(before, text):
                assert text in left                              # every group still has a copy
        pressUndo(window, app)
        assert disk(folder) == before and window.errors == [] and binNames(window) == []
    assert refused >= 3 and accepted >= 10                       # both ways were really tested


def isCopy(before, text):
    return [content for content, date in before.values()].count(text) > 1


# ---------------- the window ----------------
def testThePageStandsAfterSpaceAndDuplicates(window):
    place = window.pages.index(window.advisorPage)
    assert window.nav.item(place).text() == "Cleanup Advisor"
    assert window.pages[place - 1] is window.spacePage


def testThePageDoesNotMakeTheWindowHigher(window, app, old):
    window.show()
    highest = window.binPage.minimumSizeHint().height()
    scan(window, app, old)
    suggest(window, app)
    app.processEvents()
    assert window.advisorPage.minimumSizeHint().height() <= highest
